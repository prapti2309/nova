"""SentencePiece BPE tokenizer training, loading, and metadata utilities."""
import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class TokenizerConfig:
    vocab_size: int = 8000
    character_coverage: float = 0.9995
    pad_id: int = 0
    unk_id: int = 1
    bos_id: int = 2
    eos_id: int = 3
    model_type: str = "bpe"
    byte_fallback: bool = False


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def train_tokenizer(input_path: str, output_prefix: str, cfg: TokenizerConfig) -> dict:
    import sentencepiece as spm  # optional runtime dependency

    spm.SentencePieceTrainer.train(
        input=input_path,
        model_prefix=output_prefix,
        vocab_size=cfg.vocab_size,
        model_type=cfg.model_type,
        character_coverage=cfg.character_coverage,
        pad_id=cfg.pad_id,
        unk_id=cfg.unk_id,
        bos_id=cfg.bos_id,
        eos_id=cfg.eos_id,
        byte_fallback=cfg.byte_fallback,
    )
    model_path = Path(f"{output_prefix}.model")
    meta = {"config": asdict(cfg), "model_file": model_path.name, "sha256": file_sha256(model_path)}
    Path(f"{output_prefix}.meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def load_tokenizer(model_path: str):
    import sentencepiece as spm

    p = Path(model_path)
    if not p.is_file():
        raise FileNotFoundError(f"Tokenizer model not found: {model_path}")
    sp = spm.SentencePieceProcessor()
    sp.load(str(p))
    return sp
