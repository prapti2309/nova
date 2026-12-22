"""Streaming dataset validation, deduplication, splitting, and sequence packing."""
import hashlib
import json
import random
from pathlib import Path
from typing import Iterator


def iter_records(path: str, fmt: str = "txt") -> Iterator[str]:
    """Stream records line-by-line without loading the entire file into RAM."""
    p = Path(path)
    with p.open("r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            raw = line.strip()
            if not raw:
                continue
            if fmt == "jsonl":
                try:
                    obj = json.loads(raw)
                except ValueError:
                    continue
                text = obj.get("text", "") if isinstance(obj, dict) else ""
                if isinstance(text, str) and text.strip():
                    yield text.strip()
            else:
                yield raw


def prepare_splits(
    input_path: str,
    out_dir: str,
    fmt: str = "txt",
    val_ratio: float = 0.05,
    seed: int = 42,
) -> dict:
    rng = random.Random(seed)
    seen: set[str] = set()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    train_path = out / "train.txt"
    val_path = out / "val.txt"

    stats = {"total": 0, "duplicates": 0, "train": 0, "val": 0}
    with train_path.open("w", encoding="utf-8") as ft, val_path.open("w", encoding="utf-8") as fv:
        for text in iter_records(input_path, fmt=fmt):
            stats["total"] += 1
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            if digest in seen:
                stats["duplicates"] += 1
                continue
            seen.add(digest)
            if rng.random() < val_ratio:
                fv.write(text + "\n")
                stats["val"] += 1
            else:
                ft.write(text + "\n")
                stats["train"] += 1
    return stats


def pack_sequences(token_ids: list[int], seq_len: int) -> list[list[int]]:
    if seq_len <= 0:
        raise ValueError("seq_len must be positive")
    return [token_ids[i : i + seq_len] for i in range(0, len(token_ids) - seq_len + 1, seq_len)]
