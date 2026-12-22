"""Phase 10.1: Controlled EXP02 experiment (Tokenizer v2 + small NovaTransformer on CPU).

Strictly isolated under apps/inference/experiments/exp02/.
Does NOT touch EXP01.
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import torch

INFERENCE_DIR = Path(__file__).resolve().parents[1]
if str(INFERENCE_DIR) not in sys.path:
    sys.path.insert(0, str(INFERENCE_DIR))

from app.model import NovaTransformer, TransformerConfig
from training.dataset import pack_sequences
from training.eval_studio import evaluate_checkpoint
from training.tokenizer import TokenizerConfig, file_sha256, load_tokenizer, train_tokenizer
from training.train import TrainConfig, load_checkpoint, train


def build_corpus(corpus_dir: Path) -> tuple[Path, Path, dict]:
    corpus_dir.mkdir(parents=True, exist_ok=True)
    train_lines = [
        "Language models predict the next token given a sequence of previous tokens.",
        "Causal self-attention ensures that each token only attends to earlier positions.",
        "Rotary positional embeddings encode relative token positions inside attention.",
        "RMSNorm normalizes hidden states using the root mean square without subtracting the mean.",
        "SwiGLU combines a linear projection with a SiLU gate inside the feed-forward block.",
        "SentencePiece builds a subword vocabulary directly from raw text using BPE merges.",
        "Checkpoints store model weights, optimizer state, global step, and random number state.",
        "Atomic file writes prevent corrupted checkpoints if a training process crashes.",
        "Evaluation datasets must be kept separate from training data to avoid leakage.",
        "Perplexity is the exponential of cross-entropy loss on a valid token sequence.",
        "Validation loss helps detect overfitting when training continues for many steps.",
        "Reproducible experiments record dataset checksums, tokenizer checksums, and random seeds.",
        "FastAPI handles authenticated HTTP requests and enforces role-based access control.",
        "Cross-site request forgery protection checks a constant-time session token header.",
        "SQLite stores local development records while PostgreSQL supports multi-user scale.",
        "Retrieval-augmented generation grounds answers in relevant document chunks.",
        "Dense vector embeddings map semantically similar sentences close together in space.",
        "Cosine similarity measures the angle between normalized embedding vectors.",
        "Document ingestion validates file type, byte size, and page count before extraction.",
        "Hardware telemetry tracks available memory, disk space, and compute device status.",
    ] * 8

    eval_lines = [
        "Subword tokenization splits rare words into smaller pieces shared across the corpus.",
        "Held-out evaluation measures how well a trained model generalizes to unseen sentences.",
        "Gradient clipping limits the norm of gradients to keep optimization updates stable.",
        "Cosine learning rate decay smoothly reduces the step size toward the end of training.",
        "Deterministic splits ensure that comparisons between experiments remain trustworthy.",
        "Administrator access separates model engineering workflows from end-user conversations.",
        "Consistent checksum verification detects missing or corrupted artifact files early.",
        "Resource preflight checks prevent launching training jobs that exceed available memory.",
    ] * 4

    train_path = corpus_dir / "train.txt"
    eval_path = corpus_dir / "eval.txt"
    train_path.write_text("\n".join(train_lines) + "\n", encoding="utf-8")
    eval_path.write_text("\n".join(eval_lines) + "\n", encoding="utf-8")

    manifest = {
        "dataset_id": "nova-exp02-original-cc0",
        "version": "1.0.0",
        "licence": "CC0-1.0 (original authored technical prose)",
        "source": "authored locally for Phase 10.1 controlled CPU experiment",
        "contains_user_data": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "train": {
            "lines": len(train_lines),
            "bytes": train_path.stat().st_size,
            "sha256": file_sha256(train_path),
        },
        "eval": {
            "lines": len(eval_lines),
            "bytes": eval_path.stat().st_size,
            "sha256": file_sha256(eval_path),
        },
    }
    (corpus_dir / "dataset_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return train_path, eval_path, manifest


def main() -> None:
    exp_dir = INFERENCE_DIR / "experiments" / "exp02"
    corpus_dir = exp_dir / "corpus"
    tok_dir = exp_dir / "tokenizer"
    ckpt_dir = exp_dir / "checkpoints"
    tok_dir.mkdir(parents=True, exist_ok=True)

    train_path, eval_path, manifest = build_corpus(corpus_dir)

    tcfg = TokenizerConfig(vocab_size=512, character_coverage=1.0, pad_id=0, unk_id=1, bos_id=2, eos_id=3)
    tmeta = train_tokenizer(str(train_path), str(tok_dir / "tok"), tcfg)
    (tok_dir / "tok.meta.json").write_text(json.dumps(tmeta, indent=2), encoding="utf-8")
    sp = load_tokenizer(str(tok_dir / "tok.model"))

    tr_ids = sp.encode(train_path.read_text(encoding="utf-8"), out_type=int)
    ev_ids = sp.encode(eval_path.read_text(encoding="utf-8"), out_type=int)
    seq_len = 32
    train_batches = [torch.tensor([s], dtype=torch.long) for s in pack_sequences(tr_ids, seq_len)]
    eval_batches = [torch.tensor([s], dtype=torch.long) for s in pack_sequences(ev_ids, seq_len)]

    mcfg = TransformerConfig(
        vocab_size=sp.get_piece_size(),
        dim=96,
        n_layers=3,
        n_heads=3,
        n_kv_heads=3,
        max_seq_len=64,
    )
    probe = NovaTransformer(mcfg)
    total_params = sum(p.numel() for p in probe.parameters())
    del probe

    tconfig = TrainConfig(
        model=mcfg,
        tokenizer_sha256=tmeta["sha256"],
        batch_size=1,
        grad_accum_steps=2,
        learning_rate=1e-3,
        warmup_steps=4,
        max_steps=40,
        val_interval=10,
        seed=42,
        checkpoint_dir=str(ckpt_dir),
    )

    summary = train(tconfig, train_batches, eval_batches, pad_id=0)
    best_ckpt = ckpt_dir / "best.pt"
    best_sha = file_sha256(best_ckpt)

    eval_result = evaluate_checkpoint(
        checkpoint_path=str(best_ckpt),
        eval_batches=eval_batches,
        expected_checkpoint_sha256=best_sha,
        expected_tokenizer_sha256=tmeta["sha256"],
        pad_id=0,
        seed=42,
        device="cpu",
        evaluation_type="held_out_lm",
    )

    # Generate one short sample continuation
    ck = load_checkpoint(str(best_ckpt), expected_tokenizer_sha256=tmeta["sha256"])
    model = NovaTransformer(mcfg)
    model.load_state_dict(ck["model_state"])
    model.eval()
    prompt = "Language models predict"
    prompt_ids = torch.tensor([sp.encode(prompt, out_type=int)], dtype=torch.long)
    out_ids = model.generate(prompt_ids, max_new_tokens=16, temperature=0.8, top_k=20, seed=42)
    sample_out = sp.decode(out_ids)

    report = {
        "experiment_id": "exp02",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "total_params": total_params,
        "vocab_size": sp.get_piece_size(),
        "dataset_manifest": manifest,
        "tokenizer_sha256": tmeta["sha256"],
        "best_checkpoint_sha256": best_sha,
        "training_summary": summary,
        "held_out_evaluation": eval_result,
        "sample_prompt": prompt,
        "sample_generated": sample_out,
    }
    raw_report = json.dumps(report, indent=2)
    (exp_dir / "experiment_report.json").write_text(raw_report, encoding="utf-8")
    report_sha = hashlib.sha256(raw_report.encode("utf-8")).hexdigest()
    print(json.dumps({"report_sha256": report_sha, **report}, indent=2))


if __name__ == "__main__":
    main()
