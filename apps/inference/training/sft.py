"""Supervised Fine-Tuning (SFT) pipeline with assistant-only loss masking (Phase 10.9).

Reuses `app.model.NovaTransformer` and `training.train.atomic_save_checkpoint`.
Computes cross-entropy loss ONLY on assistant response tokens (`labels == -100`
on system/user prompt tokens and padding).
"""
from __future__ import annotations

import json
import time
from dataclasses import asdict
from pathlib import Path
from typing import Callable

import torch
import torch.nn.functional as F

from app.model import NovaTransformer, TransformerConfig
from training.train import atomic_save_checkpoint, load_checkpoint


def format_and_mask_example(
    tokenizer,
    user_text: str,
    assistant_text: str,
    *,
    max_seq_len: int = 64,
    eos_id: int = 3,
) -> tuple[list[int], list[int]]:
    """Build (input_ids, label_ids) with `-100` mask on prompt tokens."""
    prompt_str = f"User: {user_text.strip()}\nAssistant: "
    resp_str = assistant_text.strip()

    prompt_ids = tokenizer.encode(prompt_str, out_type=int)
    resp_ids = tokenizer.encode(resp_str, out_type=int) + [eos_id]

    full_ids = (prompt_ids + resp_ids)[:max_seq_len]
    labels = ([-100] * len(prompt_ids) + resp_ids)[:max_seq_len]
    return full_ids, labels


def run_sft(
    *,
    base_checkpoint_path: str,
    tokenizer,
    tokenizer_sha256: str,
    examples: list[dict],
    output_dir: str,
    max_steps: int = 120,
    learning_rate: float = 5e-4,
    grad_clip: float = 1.0,
    seed: int = 42,
    eos_id: int = 3,
    cancel_check: Callable[[], bool] | None = None,
) -> dict:
    """Fine-tune existing NovaTransformer weights using assistant-only masked CE loss."""
    torch.manual_seed(seed)
    ckpt = load_checkpoint(base_checkpoint_path, expected_tokenizer_sha256=tokenizer_sha256)
    mcfg = TransformerConfig(**ckpt["model_config"])
    model = NovaTransformer(mcfg)
    model.load_state_dict(ckpt["model_state"])
    model.train()

    encoded = []
    for ex in examples:
        if "user" not in ex or "assistant" not in ex:
            raise ValueError("Each SFT example must contain 'user' and 'assistant' keys.")
        ids, lbls = format_and_mask_example(
            tokenizer, ex["user"], ex["assistant"], max_seq_len=mcfg.max_seq_len, eos_id=eos_id
        )
        if len(ids) >= 2 and any(l != -100 for l in lbls[1:]):
            encoded.append((ids, lbls))
    if not encoded:
        raise ValueError("No valid SFT examples with unmasked assistant target tokens.")

    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate, weight_decay=0.01)
    t0 = time.monotonic()
    last_loss = 0.0
    final_step = 0
    cancelled = False

    for step in range(max_steps):
        ids, lbls = encoded[step % len(encoded)]
        x = torch.tensor([ids[:-1]], dtype=torch.long)
        y = torch.tensor([lbls[1:]], dtype=torch.long)

        optimizer.zero_grad(set_to_none=True)
        logits = model(x)
        loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1), ignore_index=-100)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), grad_clip)
        optimizer.step()

        last_loss = float(loss.item())
        final_step = step + 1
        if cancel_check and cancel_check():
            cancelled = True
            break

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    state = {
        "model_state": model.state_dict(),
        "optimizer_state": optimizer.state_dict(),
        "model_config": asdict(mcfg),
        "tokenizer_sha256": tokenizer_sha256,
        "global_step": final_step,
        "base_checkpoint_step": int(ckpt.get("global_step", 0)),
        "sft_masked": True,
    }
    atomic_save_checkpoint(state, out_path / "latest.pt")
    atomic_save_checkpoint(state, out_path / "best.pt")

    summary = {
        "final_step": final_step,
        "final_sft_loss": round(last_loss, 6),
        "examples_used": len(encoded),
        "elapsed_seconds": round(time.monotonic() - t0, 3),
        "cancelled": cancelled,
        "sft_masked": True,
    }
    (out_path.parent / "sft_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
