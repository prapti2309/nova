"""Phase 10.6.17: Official Tokenizer v3 (vocab=2048, byte_fallback=True) + EXP05 training & BPB comparison."""
import ctypes
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import torch
import torch.nn.functional as F

INFERENCE_DIR = Path(__file__).resolve().parents[1]
if str(INFERENCE_DIR) not in sys.path:
    sys.path.insert(0, str(INFERENCE_DIR))

from app.model import NovaTransformer, TransformerConfig
from training.dataset import pack_sequences
from training.eval_studio import evaluate_checkpoint
from training.tokenizer import TokenizerConfig, file_sha256, load_tokenizer, train_tokenizer
from training.train import TrainConfig, load_checkpoint, train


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


def compute_bpb(ckpt_path: str, tokenizer, raw_text: str, seq_len: int = 32, pad_id: int = 0) -> dict:
    raw_bytes = len(raw_text.encode("utf-8"))
    ids = tokenizer.encode(raw_text, out_type=int)
    seqs = pack_sequences(ids, seq_len)
    batches = [torch.tensor([s], dtype=torch.long) for s in seqs]

    ck = load_checkpoint(ckpt_path)
    cfg = TransformerConfig(**ck["model_config"])
    model = NovaTransformer(cfg)
    model.load_state_dict(ck["model_state"])
    model.eval()

    total_nll = 0.0
    total_tokens = 0
    with torch.no_grad():
        for b in batches:
            x, y = b[:, :-1], b[:, 1:]
            logits = model(x)
            loss_sum = F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1), ignore_index=pad_id, reduction="sum")
            total_nll += float(loss_sum.item())
            total_tokens += int((y != pad_id).sum().item())

    bpb = total_nll / (raw_bytes * math.log(2.0))
    return {
        "raw_utf8_bytes": raw_bytes,
        "evaluated_tokens": total_tokens,
        "total_nll_nats": round(total_nll, 4),
        "bpb": round(bpb, 6),
        "mean_loss_nats": round(total_nll / max(1, total_tokens), 6),
    }


def main() -> None:
    ram_before = avail_ram_mb()
    if ram_before < 400:
        raise RuntimeError(f"Insufficient RAM: {ram_before} MiB < 400 MiB")

    corpus_dir = INFERENCE_DIR / "experiments" / "exp04" / "corpus_v3"
    exp_dir = INFERENCE_DIR / "experiments" / "exp05"
    tok_dir = exp_dir / "tokenizer"
    ckpt_dir = exp_dir / "checkpoints"
    tok_dir.mkdir(parents=True, exist_ok=True)

    train_txt = (corpus_dir / "train.txt").read_text(encoding="utf-8")
    val_txt = (corpus_dir / "val.txt").read_text(encoding="utf-8")
    test_txt = (corpus_dir / "test.txt").read_text(encoding="utf-8")

    # Stage A: Train official Tokenizer v3
    tcfg = TokenizerConfig(vocab_size=2048, character_coverage=1.0, pad_id=0, unk_id=1, bos_id=2, eos_id=3, byte_fallback=True)
    tmeta = train_tokenizer(str(corpus_dir / "train.txt"), str(tok_dir / "tok"), tcfg)
    tok_v3_path = tok_dir / "tok.model"
    sp3 = load_tokenizer(str(tok_v3_path))
    sp2 = load_tokenizer(str(INFERENCE_DIR / "experiments" / "exp02" / "tokenizer" / "tok.model"))

    # Stage B: Domain quality gate
    samples_map = {
        "literary": "Alice was beginning to get very tired of sitting by her sister on the bank.",
        "technical": "Causal self-attention ensures tokens only attend to earlier positions.",
        "chat": "Hello! Can you explain how checkpoints work in simple terms?",
        "code": "def add(a, b): return a + b # sum two numbers",
    }
    tok_compare = {}
    for domain, s in samples_map.items():
        w = len(s.split())
        i2 = sp2.encode(s, out_type=int)
        i3 = sp3.encode(s, out_type=int)
        tok_compare[domain] = {
            "v2_tokens": len(i2),
            "v2_tok_per_word": round(len(i2) / w, 2),
            "v2_unk": sum(1 for i in i2 if i == 1),
            "v3_tokens": len(i3),
            "v3_tok_per_word": round(len(i3) / w, 2),
            "v3_unk": sum(1 for i in i3 if i == 1),
            "v3_roundtrip_ok": sp3.decode(i3) == s,
        }

    # Stage C: Train EXP05 from scratch
    tr_ids = sp3.encode(train_txt, out_type=int)
    va_ids = sp3.encode(val_txt, out_type=int)
    te_ids = sp3.encode(test_txt, out_type=int)
    seq_len = 32
    train_batches = [torch.tensor([s], dtype=torch.long) for s in pack_sequences(tr_ids, seq_len)]
    val_batches = [torch.tensor([s], dtype=torch.long) for s in pack_sequences(va_ids, seq_len)]
    test_batches = [torch.tensor([s], dtype=torch.long) for s in pack_sequences(te_ids, seq_len)]

    mcfg = TransformerConfig(vocab_size=sp3.get_piece_size(), dim=96, n_layers=3, n_heads=3, n_kv_heads=3, max_seq_len=64)
    probe = NovaTransformer(mcfg)
    total_params = sum(p.numel() for p in probe.parameters())
    del probe

    tconfig = TrainConfig(
        model=mcfg,
        tokenizer_sha256=tmeta["sha256"],
        batch_size=1,
        grad_accum_steps=4,
        learning_rate=1e-3,
        warmup_steps=20,
        max_steps=800,
        val_interval=100,
        seed=42,
        checkpoint_dir=str(ckpt_dir),
    )
    summary = train(tconfig, train_batches, val_batches[:40], pad_id=0, cancel_check=lambda: avail_ram_mb() < 400)
    ram_after = avail_ram_mb()

    best5 = ckpt_dir / "best.pt"
    latest5 = ckpt_dir / "latest.pt"
    best5_sha = file_sha256(best5)
    latest5_sha = file_sha256(latest5)

    # Stage E: Token-level eval + BPB comparison vs EXP04
    eval5_val = evaluate_checkpoint(checkpoint_path=str(best5), eval_batches=val_batches, expected_checkpoint_sha256=best5_sha, expected_tokenizer_sha256=tmeta["sha256"], pad_id=0, seed=42, device="cpu", evaluation_type="full_val_split")
    eval5_test = evaluate_checkpoint(checkpoint_path=str(best5), eval_batches=test_batches, expected_checkpoint_sha256=best5_sha, expected_tokenizer_sha256=tmeta["sha256"], pad_id=0, seed=42, device="cpu", evaluation_type="held_out_test_split")

    best4 = str(INFERENCE_DIR / "experiments" / "exp04" / "checkpoints" / "best.pt")
    bpb_exp04_val = compute_bpb(best4, sp2, val_txt)
    bpb_exp04_test = compute_bpb(best4, sp2, test_txt)
    bpb_exp05_val = compute_bpb(str(best5), sp3, val_txt)
    bpb_exp05_test = compute_bpb(str(best5), sp3, test_txt)

    # Fixed prompt generation
    ck5 = load_checkpoint(str(best5), expected_tokenizer_sha256=tmeta["sha256"])
    m5 = NovaTransformer(mcfg)
    m5.load_state_dict(ck5["model_state"])
    m5.eval()
    prompts = ["Alice was beginning to get", "The art of war is", "Hello, how are you?", "Language models predict"]
    gen_samples = []
    for p in prompts:
        p_ids = torch.tensor([sp3.encode(p, out_type=int)], dtype=torch.long)
        out_ids = m5.generate(p_ids, max_new_tokens=24, temperature=0.8, top_k=20, seed=42, eos_id=3, repetition_penalty=1.2)
        gen_samples.append({"prompt": p, "output": sp3.decode(out_ids)})

    out = {
        "experiment_id": "exp05",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "total_params": total_params,
        "tokenizer_v3_vocab_size": sp3.get_piece_size(),
        "tokenizer_v3_sha256": tmeta["sha256"],
        "best_checkpoint_sha256": best5_sha,
        "latest_checkpoint_sha256": latest5_sha,
        "ram_before_mb": ram_before,
        "ram_after_mb": ram_after,
        "tokenizer_compare": tok_compare,
        "training_summary": summary,
        "exp05_eval_val": eval5_val,
        "exp05_eval_test": eval5_test,
        "bpb": {
            "exp04_val": bpb_exp04_val,
            "exp04_test": bpb_exp04_test,
            "exp05_val": bpb_exp05_val,
            "exp05_test": bpb_exp05_test,
        },
        "samples": gen_samples,
    }
    raw = json.dumps(out, indent=2)
    (exp_dir / "experiment_report.json").write_text(raw, encoding="utf-8")
    (INFERENCE_DIR.parent.parent / "NOVA_PHASE_10_6_17_EXP05_METRICS.json").write_text(raw, encoding="utf-8")
    print(raw)


if __name__ == "__main__":
    main()
