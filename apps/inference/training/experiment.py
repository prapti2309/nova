"""Experiment management, dataset manifests, evaluation metrics, and overfitting detection."""
import json
import math
import platform
from datetime import datetime, timezone
from pathlib import Path

from training.tokenizer import file_sha256


def compute_perplexity(loss: float) -> float:
    """Numerically safe perplexity from cross-entropy loss."""
    if not math.isfinite(loss) or loss < 0:
        raise ValueError("Loss must be a finite non-negative number.")
    return round(math.exp(min(loss, 50.0)), 4)


def detect_overfitting(train_loss: float, val_loss: float, gap_threshold: float = 0.5) -> dict:
    gap = round(val_loss - train_loss, 4)
    return {"loss_gap": gap, "overfitting_warning": gap > gap_threshold}


def build_dataset_manifest(
    dataset_id: str,
    version: str,
    source: str,
    licence: str,
    file_path: str,
    token_count: int,
    split_stats: dict,
    collection_method: str = "local",
) -> dict:
    p = Path(file_path)
    text = p.read_text(encoding="utf-8")
    return {
        "dataset_id": dataset_id,
        "version": version,
        "source": source,
        "licence": licence,
        "collection_method": collection_method,
        "file_sha256": file_sha256(p),
        "bytes": p.stat().st_size,
        "characters": len(text),
        "tokens": token_count,
        "splits": split_stats,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def init_experiment_dir(base_dir: str, exp_id: str, config: dict) -> Path:
    exp_dir = Path(base_dir) / exp_id
    if exp_dir.exists():
        raise FileExistsError(f"Experiment directory already exists (immutable guard): {exp_dir}")
    for sub in ("corpus", "tokenizer", "checkpoints", "metrics", "reports"):
        (exp_dir / sub).mkdir(parents=True, exist_ok=False)
    meta = {
        "experiment_id": exp_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "config": config,
    }
    (exp_dir / "config.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return exp_dir
