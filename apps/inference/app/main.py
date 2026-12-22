import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.model import NovaTransformer, TransformerConfig
from training.tokenizer import file_sha256, load_tokenizer
from training.train import load_checkpoint

_checkpoint_path = os.getenv("NOVA_CHECKPOINT_PATH", "").strip()
_tokenizer_path = os.getenv("NOVA_TOKENIZER_PATH", "").strip()
_model: Optional[NovaTransformer] = None
_tokenizer = None
_meta: dict = {}


def _try_load() -> None:
    global _model, _tokenizer, _meta
    if not _checkpoint_path or not _tokenizer_path:
        return
    ckpt_file = Path(_checkpoint_path)
    tok_file = Path(_tokenizer_path)
    if not ckpt_file.is_file() or not tok_file.is_file():
        return
    import torch

    tok_hash = file_sha256(tok_file)
    ckpt = load_checkpoint(str(ckpt_file), expected_tokenizer_sha256=tok_hash)
    cfg = TransformerConfig(**ckpt["model_config"])
    model = NovaTransformer(cfg)
    model.load_state_dict(ckpt["model_state"])
    model.eval()
    sp = load_tokenizer(str(tok_file))
    _model = model
    _tokenizer = sp
    _meta = {
        "checkpoint_path": str(ckpt_file),
        "global_step": ckpt.get("global_step"),
        "best_val_loss": ckpt.get("best_val_loss"),
        "tokenizer_sha256": tok_hash,
        "params": sum(p.numel() for p in model.parameters()),
        "experimental": True,
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        _try_load()
    except Exception:
        pass
    yield


app = FastAPI(title="N.O.V.A. PyTorch Inference Service", version="1.69.0", lifespan=lifespan)


class MessageItem(BaseModel):
    role: str
    content: str


class GenerateRequest(BaseModel):
    messages: list[MessageItem] = Field(min_length=1)
    context: Optional[str] = Field(default=None, max_length=16000)
    max_new_tokens: int = Field(default=32, ge=1, le=2048)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    top_k: int = Field(default=10, ge=0, le=200)
    top_p: float = Field(default=0.9, ge=0.0, le=1.0)
    seed: Optional[int] = 42


@app.get("/health")
def health():
    return {"status": "ok", "service": "nova-inference"}


@app.get("/ready")
def ready():
    loaded = _model is not None and _tokenizer is not None
    return {
        "status": "ready" if loaded else "unavailable",
        "model_loaded": loaded,
        "meta": _meta if loaded else None,
        "detail": (
            "Experimental checkpoint loaded."
            if loaded
            else "No verified checkpoint/tokenizer loaded. Set NOVA_CHECKPOINT_PATH and NOVA_TOKENIZER_PATH."
        ),
    }


@app.post("/generate")
def generate(payload: GenerateRequest):
    if _model is None or _tokenizer is None:
        raise HTTPException(
            status_code=503,
            detail="No verified N.O.V.A. checkpoint is loaded in the inference service.",
        )

    import torch

    prompt = payload.messages[-1].content
    prompt_ids = _tokenizer.encode(prompt, out_type=int)
    if payload.context:
        ctx_ids = _tokenizer.encode(payload.context, out_type=int)
        # Preserve the original user prompt while enforcing max_seq_len
        budget_for_ctx = max(0, _model.cfg.max_seq_len - len(prompt_ids))
        ids = (ctx_ids[:budget_for_ctx] + prompt_ids) if budget_for_ctx > 0 else prompt_ids[-_model.cfg.max_seq_len :]
    else:
        ids = prompt_ids[-_model.cfg.max_seq_len :]
    if not ids:
        ids = [_tokenizer.bos_id()]
    idx = torch.tensor([ids], dtype=torch.long)

    t0 = time.monotonic()
    gen_ids = _model.generate(
        idx,
        max_new_tokens=payload.max_new_tokens,
        temperature=payload.temperature,
        top_k=payload.top_k,
        top_p=payload.top_p,
        seed=payload.seed,
    )
    text = _tokenizer.decode(gen_ids)
    _ = time.monotonic() - t0

    def _stream():
        for ch in text.split(" "):
            yield ch + " "

    return StreamingResponse(_stream(), media_type="text/plain")
