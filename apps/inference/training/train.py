"""Reproducible PyTorch training loop reusing app.model.NovaTransformer."""
import json
import math
import os
import random
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

from datetime import datetime, timezone
from app.model import NovaTransformer, TransformerConfig
from training.experiment import compute_perplexity, detect_overfitting


@dataclass
class TrainConfig:
    model: TransformerConfig
    tokenizer_sha256: str = ""
    batch_size: int = 2
    grad_accum_steps: int = 4
    learning_rate: float = 3e-4
    weight_decay: float = 0.01
    warmup_steps: int = 10
    max_steps: int = 100
    grad_clip: float = 1.0
    val_interval: int = 25
    seed: int = 42
    checkpoint_dir: str = "./checkpoints"


def atomic_save_checkpoint(state: dict, target_path: Path) -> None:
    import torch

    target_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(target_path.parent), suffix=".tmp")
    os.close(fd)
    try:
        torch.save(state, tmp_name)
        os.replace(tmp_name, target_path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def load_checkpoint(path: str, expected_tokenizer_sha256: str = "") -> dict:
    import torch

    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    if "model_state" not in ckpt or "model_config" not in ckpt:
        raise ValueError("Checkpoint is missing required model_state or model_config.")
    if expected_tokenizer_sha256 and ckpt.get("tokenizer_sha256") != expected_tokenizer_sha256:
        raise ValueError("Checkpoint tokenizer checksum does not match.")
    return ckpt


def lr_schedule(step: int, cfg: TrainConfig) -> float:
    if step < cfg.warmup_steps:
        return cfg.learning_rate * (step + 1) / max(1, cfg.warmup_steps)
    progress = (step - cfg.warmup_steps) / max(1, cfg.max_steps - cfg.warmup_steps)
    progress = min(1.0, max(0.0, progress))
    return cfg.learning_rate * 0.5 * (1.0 + math.cos(math.pi * progress))


def build_training_metadata(cfg: TrainConfig) -> dict:
    return {
        "model_config": asdict(cfg.model),
        "tokenizer_sha256": cfg.tokenizer_sha256,
        "max_steps": cfg.max_steps,
        "seed": cfg.seed,
    }


def dev_cpu_config() -> TrainConfig:
    """Conservative development config suitable for an 8 GB RAM CPU machine."""
    return TrainConfig(
        model=TransformerConfig(vocab_size=256, dim=64, n_layers=2, n_heads=2, n_kv_heads=2, max_seq_len=64),
        batch_size=2,
        grad_accum_steps=2,
        learning_rate=3e-4,
        warmup_steps=2,
        max_steps=10,
        val_interval=5,
        seed=42,
    )


def evaluate(model: NovaTransformer, val_batches: list, pad_id: int = 0) -> float:
    import torch
    import torch.nn.functional as F

    model.eval()
    total_loss = 0.0
    count = 0
    with torch.no_grad():
        for batch in val_batches:
            x, y = batch[:, :-1], batch[:, 1:]
            logits = model(x)
            loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1), ignore_index=pad_id)
            total_loss += float(loss.item())
            count += 1
    model.train()
    return total_loss / max(1, count)


def _capture_rng_state() -> dict:
    import torch

    state: dict = {
        "torch_cpu": torch.get_rng_state(),
        "python": random.getstate(),
    }
    if torch.cuda.is_available():
        state["torch_cuda"] = torch.cuda.get_rng_state_all()
    try:
        import numpy as np

        state["numpy"] = np.random.get_state()
    except ImportError:
        pass
    return state


def _restore_rng_state(rng_state: dict | None) -> bool:
    if not rng_state:
        return False
    import torch

    if "torch_cpu" in rng_state:
        torch.set_rng_state(rng_state["torch_cpu"])
    if "python" in rng_state:
        random.setstate(rng_state["python"])
    if "torch_cuda" in rng_state and torch.cuda.is_available():
        torch.cuda.set_rng_state_all(rng_state["torch_cuda"])
    if "numpy" in rng_state:
        try:
            import numpy as np

            np.random.set_state(rng_state["numpy"])
        except ImportError:
            pass
    return True


def train(
    cfg: TrainConfig,
    train_batches: list,
    val_batches: list,
    pad_id: int = 0,
    resume_path: str | None = None,
    cancel_check: Callable[[], bool] | None = None,
) -> dict:
    """Complete causal LM training loop with AdamW, grad accumulation, clipping, validation, RNG state, cooperative cancel, and atomic resume."""
    import time
    import torch
    import torch.nn.functional as F

    torch.manual_seed(cfg.seed)
    random.seed(cfg.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = NovaTransformer(cfg.model).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=cfg.learning_rate, weight_decay=cfg.weight_decay)

    start_step = 0
    best_val = float("inf")
    rng_restored = False
    if resume_path:
        ckpt = load_checkpoint(resume_path, expected_tokenizer_sha256=cfg.tokenizer_sha256)
        model.load_state_dict(ckpt["model_state"])
        if "optimizer_state" in ckpt:
            optimizer.load_state_dict(ckpt["optimizer_state"])
        start_step = int(ckpt.get("global_step", 0))
        best_val = float(ckpt.get("best_val_loss", float("inf")))
        rng_restored = _restore_rng_state(ckpt.get("rng_state"))

    model.train()
    ckpt_dir = Path(cfg.checkpoint_dir)
    t0 = time.monotonic()
    tokens_seen = 0
    last_train_loss = 0.0
    last_val_loss = None
    final_step = start_step
    cancelled = False

    for step in range(start_step, cfg.max_steps):
        lr = lr_schedule(step, cfg)
        for pg in optimizer.param_groups:
            pg["lr"] = lr

        optimizer.zero_grad(set_to_none=True)
        step_loss = 0.0
        for acc in range(cfg.grad_accum_steps):
            batch = train_batches[(step * cfg.grad_accum_steps + acc) % len(train_batches)].to(device)
            x, y = batch[:, :-1], batch[:, 1:]
            logits = model(x)
            loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1), ignore_index=pad_id)
            (loss / cfg.grad_accum_steps).backward()
            step_loss += float(loss.item()) / cfg.grad_accum_steps
            tokens_seen += int(y.numel())

        torch.nn.utils.clip_grad_norm_(model.parameters(), cfg.grad_clip)
        optimizer.step()
        last_train_loss = step_loss
        final_step = step + 1

        should_cancel = bool(cancel_check and cancel_check())
        is_eval_step = (step + 1) % cfg.val_interval == 0 or (step + 1) == cfg.max_steps or should_cancel
        if is_eval_step:
            last_val_loss = evaluate(model, [b.to(device) for b in val_batches], pad_id=pad_id) if val_batches else None
            overfit = detect_overfitting(last_train_loss, last_val_loss) if last_val_loss is not None else {"loss_gap": None, "overfitting_warning": False}
            ppl = compute_perplexity(last_val_loss) if last_val_loss is not None else None
            if last_val_loss is not None and last_val_loss < best_val:
                best_val = last_val_loss
                is_best = True
            else:
                is_best = False

            rec = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "global_step": step + 1,
                "train_loss": round(last_train_loss, 6),
                "val_loss": round(last_val_loss, 6) if last_val_loss is not None else None,
                "perplexity": ppl,
                "lr": lr,
                "tokens_processed": tokens_seen,
                "best_val_loss": round(best_val, 6) if math.isfinite(best_val) else None,
                "overfitting_warning": overfit["overfitting_warning"],
                "cancelled": should_cancel,
            }
            metrics_file = ckpt_dir.parent / "metrics" / "metrics.jsonl"
            metrics_file.parent.mkdir(parents=True, exist_ok=True)
            with metrics_file.open("a", encoding="utf-8") as mf:
                mf.write(json.dumps(rec) + "\n")

            state = {
                "model_state": model.state_dict(),
                "optimizer_state": optimizer.state_dict(),
                "model_config": asdict(cfg.model),
                "tokenizer_sha256": cfg.tokenizer_sha256,
                "global_step": step + 1,
                "best_val_loss": best_val,
                "rng_state": _capture_rng_state(),
            }
            atomic_save_checkpoint(state, ckpt_dir / "latest.pt")
            if is_best:
                atomic_save_checkpoint(state, ckpt_dir / "best.pt")

        if should_cancel:
            cancelled = True
            break

    summary = {
        "final_step": final_step,
        "train_loss": round(last_train_loss, 6),
        "val_loss": round(last_val_loss, 6) if last_val_loss is not None else None,
        "perplexity": compute_perplexity(last_val_loss) if last_val_loss is not None else None,
        "best_val_loss": round(best_val, 6) if math.isfinite(best_val) else None,
        "tokens_processed": tokens_seen,
        "elapsed_seconds": round(time.monotonic() - t0, 3),
        "device": str(device),
        "checkpoint_dir": str(ckpt_dir),
        "cancelled": cancelled,
        "rng_restored": rng_restored,
    }
    report_file = ckpt_dir.parent / "reports" / "report.json"
    report_file.parent.mkdir(parents=True, exist_ok=True)
    report_file.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
