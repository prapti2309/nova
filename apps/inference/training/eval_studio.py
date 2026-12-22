"""Independent PyTorch model evaluation engine (Phase 09.7).

Loads registered checkpoints safely with SHA-256 and tokenizer checks, runs
deterministic torch.no_grad() evaluation, and computes genuine loss, perplexity,
top-1/top-5 next-token accuracy, and throughput. Never fabricates metrics.
"""
from __future__ import annotations

import hashlib
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.model import NovaTransformer, TransformerConfig
from training.experiment import compute_perplexity
from training.train import load_checkpoint


def evaluate_checkpoint(
    *,
    checkpoint_path: str,
    eval_batches: list,
    expected_checkpoint_sha256: str = "",
    expected_tokenizer_sha256: str = "",
    pad_id: int = 0,
    seed: int = 42,
    device: str = "cpu",
    evaluation_type: str = "held_out_lm",
) -> dict[str, Any]:
    import torch
    import torch.nn.functional as F

    p = Path(checkpoint_path)
    if not p.is_file():
        raise FileNotFoundError("Checkpoint file not found.")
    raw = p.read_bytes()
    actual_sha = hashlib.sha256(raw).hexdigest()
    if expected_checkpoint_sha256 and actual_sha != expected_checkpoint_sha256:
        raise ValueError("Checkpoint SHA-256 mismatch.")
    if not eval_batches:
        raise ValueError("Evaluation dataset is empty.")

    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested for evaluation but unavailable.")
    dev = torch.device(device)

    torch.manual_seed(seed)
    ckpt = load_checkpoint(str(p), expected_tokenizer_sha256=expected_tokenizer_sha256)
    cfg = TransformerConfig(**ckpt["model_config"])
    model = NovaTransformer(cfg).to(dev)
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    total_loss = 0.0
    total_tokens = 0
    top1_correct = 0
    top5_correct = 0
    k_top = min(5, cfg.vocab_size)
    t0 = time.monotonic()

    with torch.no_grad():
        for batch in eval_batches:
            b = batch.to(dev)
            x, y = b[:, :-1], b[:, 1:]
            logits = model(x)
            loss = F.cross_entropy(
                logits.reshape(-1, logits.size(-1)),
                y.reshape(-1),
                ignore_index=pad_id,
                reduction="sum",
            )
            mask = y != pad_id
            n_tok = int(mask.sum().item())
            if n_tok == 0:
                continue
            total_loss += float(loss.item())
            total_tokens += n_tok

            preds_top1 = logits.argmax(dim=-1)
            top1_correct += int(((preds_top1 == y) & mask).sum().item())

            topk = logits.topk(k_top, dim=-1).indices
            top5_hit = (topk == y.unsqueeze(-1)).any(dim=-1)
            top5_correct += int((top5_hit & mask).sum().item())

    elapsed = max(1e-6, time.monotonic() - t0)
    if total_tokens == 0:
        raise ValueError("Evaluation dataset contained zero non-padding tokens.")

    mean_loss = total_loss / total_tokens
    ppl = compute_perplexity(mean_loss) if math.isfinite(mean_loss) else None

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "evaluation_type": evaluation_type,
        "checkpoint_sha256": actual_sha,
        "tokenizer_sha256": ckpt.get("tokenizer_sha256", ""),
        "global_step": int(ckpt.get("global_step", 0)),
        "device": str(dev),
        "seed": seed,
        "token_count": total_tokens,
        "eval_loss": round(mean_loss, 6),
        "perplexity": ppl,
        "top1_accuracy": round(top1_correct / total_tokens, 6),
        "top5_accuracy": round(top5_correct / total_tokens, 6) if cfg.vocab_size >= 5 else None,
        "elapsed_seconds": round(elapsed, 4),
        "tokens_per_second": round(total_tokens / elapsed, 2),
        "disclaimer": "Automatic language-model metrics do not prove semantic understanding.",
    }
