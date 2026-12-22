"""Phase 10.6.11: Controlled EXP04 training on document-isolated corpus_v3.

Strictly isolated under apps/inference/experiments/exp04/.
Does NOT modify EXP01, EXP02, EXP03, or Tokenizer v2.
"""
import ctypes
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
from training.tokenizer import file_sha256, load_tokenizer
from training.train import TrainConfig, load_checkpoint, train

EXP02_TOK = INFERENCE_DIR / "experiments" / "exp02" / "tokenizer" / "tok.model"
EXP02_TOK_SHA = "64863f136acc0d9615e171680b3796c1f0570128e04214eb9911321c6b95104d"


def avail_ram_mb() -> float:
    class MS(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    s = MS()
    s.dwLength = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
    return round(s.ullAvailPhys / (1024 ** 2), 1)


def main() -> None:
    ram_before = avail_ram_mb()
    if ram_before < 400:
        raise RuntimeError(f"Insufficient available RAM before training: {ram_before} MiB < 400 MiB")

    tok_sha = file_sha256(EXP02_TOK)
    if tok_sha != EXP02_TOK_SHA:
        raise ValueError(f"Tokenizer v2 checksum mismatch: {tok_sha}")

    corpus_dir = INFERENCE_DIR / "experiments" / "exp04" / "corpus_v3"
    manifest = json.loads((corpus_dir / "dataset_manifest.json").read_text(encoding="utf-8"))
    for split in ("train", "val", "test"):
        fp = corpus_dir / f"{split}.txt"
        actual_sha = file_sha256(fp)
        expected_sha = manifest["splits"][split]["sha256"]
        if actual_sha != expected_sha:
            raise ValueError(f"{split}.txt SHA-256 mismatch: {actual_sha} != {expected_sha}")

    sp = load_tokenizer(str(EXP02_TOK))
    seq_len = 32
    tr_ids = sp.encode((corpus_dir / "train.txt").read_text(encoding="utf-8"), out_type=int)
    va_ids = sp.encode((corpus_dir / "val.txt").read_text(encoding="utf-8"), out_type=int)
    te_ids = sp.encode((corpus_dir / "test.txt").read_text(encoding="utf-8"), out_type=int)

    train_batches = [torch.tensor([s], dtype=torch.long) for s in pack_sequences(tr_ids, seq_len)]
    val_batches = [torch.tensor([s], dtype=torch.long) for s in pack_sequences(va_ids, seq_len)]
    test_batches = [torch.tensor([s], dtype=torch.long) for s in pack_sequences(te_ids, seq_len)]

    # Use a fixed 40-batch slice of val for fast periodic checks every 20 steps;
    # run the FULL val and FULL test splits after training finishes.
    val_batches_periodic = val_batches[:40]

    exp_dir = INFERENCE_DIR / "experiments" / "exp04"
    ckpt_dir = exp_dir / "checkpoints"
    mcfg = TransformerConfig(
        vocab_size=sp.get_piece_size(),
        dim=96,
        n_layers=3,
        n_heads=3,
        n_kv_heads=3,
        max_seq_len=64,
    )
    tconfig = TrainConfig(
        model=mcfg,
        tokenizer_sha256=tok_sha,
        batch_size=1,
        grad_accum_steps=4,
        learning_rate=1e-3,
        warmup_steps=20,
        max_steps=800,
        val_interval=20,
        seed=42,
        checkpoint_dir=str(ckpt_dir),
    )

    summary = train(
        tconfig,
        train_batches,
        val_batches_periodic,
        pad_id=0,
        cancel_check=lambda: avail_ram_mb() < 400,
    )
    ram_after_train = avail_ram_mb()

    best_ckpt = ckpt_dir / "best.pt"
    latest_ckpt = ckpt_dir / "latest.pt"
    best_sha = file_sha256(best_ckpt)
    latest_sha = file_sha256(latest_ckpt)

    eval_best_val = evaluate_checkpoint(checkpoint_path=str(best_ckpt), eval_batches=val_batches, expected_checkpoint_sha256=best_sha, expected_tokenizer_sha256=tok_sha, pad_id=0, seed=42, device="cpu", evaluation_type="full_val_split")
    eval_best_test = evaluate_checkpoint(checkpoint_path=str(best_ckpt), eval_batches=test_batches, expected_checkpoint_sha256=best_sha, expected_tokenizer_sha256=tok_sha, pad_id=0, seed=42, device="cpu", evaluation_type="held_out_test_split")
    eval_latest_test = evaluate_checkpoint(checkpoint_path=str(latest_ckpt), eval_batches=test_batches, expected_checkpoint_sha256=latest_sha, expected_tokenizer_sha256=tok_sha, pad_id=0, seed=42, device="cpu", evaluation_type="held_out_test_split")

    # Controlled apples-to-apples comparison on exp03/corpus/eval.txt
    exp03_ev_ids = sp.encode((INFERENCE_DIR / "experiments" / "exp03" / "corpus" / "eval.txt").read_text(encoding="utf-8"), out_type=int)
    exp03_ev_batches = [torch.tensor([s], dtype=torch.long) for s in pack_sequences(exp03_ev_ids, 32)]
    eval_exp04_on_exp03_set = evaluate_checkpoint(checkpoint_path=str(best_ckpt), eval_batches=exp03_ev_batches, expected_checkpoint_sha256=best_sha, expected_tokenizer_sha256=tok_sha, pad_id=0, seed=42, device="cpu", evaluation_type="controlled_exp03_eval_set")

    # Generation samples from best.pt
    ck = load_checkpoint(str(best_ckpt), expected_tokenizer_sha256=tok_sha)
    model = NovaTransformer(mcfg)
    model.load_state_dict(ck["model_state"])
    model.eval()
    prompts = [
        "Alice was beginning to get",
        "The art of war is",
        "Hello, how are you?",
        "Language models predict",
    ]
    samples = []
    for p in prompts:
        p_ids = torch.tensor([sp.encode(p, out_type=int)], dtype=torch.long)
        raw_out = model.generate(p_ids, max_new_tokens=24, temperature=0.8, top_k=20, seed=42)
        pen_out = model.generate(p_ids, max_new_tokens=24, temperature=0.8, top_k=20, seed=42, eos_id=3, repetition_penalty=1.2)
        samples.append(
            {
                "prompt": p,
                "default_output": sp.decode(raw_out),
                "rep_penalty_1_2_output": sp.decode(pen_out),
            }
        )

    out = {
        "experiment_id": "exp04",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "total_params": 430752,
        "tokenizer_sha256": tok_sha,
        "best_checkpoint_sha256": best_sha,
        "latest_checkpoint_sha256": latest_sha,
        "ram_before_mb": ram_before,
        "ram_after_train_mb": ram_after_train,
        "training_summary": summary,
        "eval_best_full_val": eval_best_val,
        "eval_best_full_test": eval_best_test,
        "eval_latest_full_test": eval_latest_test,
        "eval_on_shared_exp03_set": eval_exp04_on_exp03_set,
        "samples": samples,
    }
    raw_json = json.dumps(out, indent=2)
    (exp_dir / "experiment_report.json").write_text(raw_json, encoding="utf-8")
    (INFERENCE_DIR.parent.parent / "NOVA_PHASE_10_6_11_EXP04_METRICS.json").write_text(raw_json, encoding="utf-8")
    print(raw_json)


if __name__ == "__main__":
    main()
