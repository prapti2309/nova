"""Phase 10.9.5: Controlled EXP10 SFT on Databricks Dolly-15k (fit64, CC BY-SA 3.0) from EXP05 best.pt."""
import ctypes
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import torch
import torch.nn.functional as F

INFERENCE_DIR = Path(__file__).resolve().parents[1]
if str(INFERENCE_DIR) not in sys.path:
    sys.path.insert(0, str(INFERENCE_DIR))

from app.model import NovaTransformer, TransformerConfig
from scripts.run_phase107_bench import PROMPTS
from training.sft import format_and_mask_example, run_sft
from training.tokenizer import file_sha256, load_tokenizer
from training.train import load_checkpoint

EXP05_BEST = INFERENCE_DIR / "experiments" / "exp05" / "checkpoints" / "best.pt"
EXP05_BEST_SHA = "e3acf458a19dac682f1568dbb60b5d546f24b4abb1cddf6285ac3aef3e654f6c"
TOK3_PATH = INFERENCE_DIR / "experiments" / "exp05" / "tokenizer" / "tok.model"
TOK3_SHA = "77142467a0d63ff95e572755739ef8e3a9b2ef097c5e7c7109f2597c4d971a3a"
RAW_DOLLY = INFERENCE_DIR / "experiments" / "exp10" / "raw" / "databricks-dolly-15k.jsonl"
RAW_DOLLY_SHA = "2df9083338b4abd6bceb5635764dab5d833b393b55759dffb0959b6fcbf794ec"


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


def eval_sft_loss(ckpt_path: Path, sp, items: list[dict]) -> dict:
    ck = load_checkpoint(str(ckpt_path), expected_tokenizer_sha256=TOK3_SHA)
    model = NovaTransformer(TransformerConfig(**ck["model_config"]))
    model.load_state_dict(ck["model_state"])
    model.eval()
    total_loss = 0.0
    total_tok = 0
    with torch.no_grad():
        for ex in items:
            ids, lbls = format_and_mask_example(sp, ex["user"], ex["assistant"], max_seq_len=64, eos_id=3)
            if len(ids) < 2:
                continue
            x = torch.tensor([ids[:-1]], dtype=torch.long)
            y = torch.tensor([lbls[1:]], dtype=torch.long)
            n = int((y != -100).sum().item())
            if n == 0:
                continue
            logits = model(x)
            total_loss += float(F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1), ignore_index=-100, reduction="sum").item())
            total_tok += n
    return {"tokens": total_tok, "mean_sft_loss": round(total_loss / max(1, total_tok), 6)}


def run_12_prompts(ckpt_path: Path, sp) -> tuple[list[dict], int, float]:
    ck = load_checkpoint(str(ckpt_path), expected_tokenizer_sha256=TOK3_SHA)
    model = NovaTransformer(TransformerConfig(**ck["model_config"]))
    model.load_state_dict(ck["model_state"])
    model.eval()
    rows = []
    eos_hits = 0
    for pid, cat, prompt in PROMPTS:
        p = f"User: {prompt}\nAssistant: "
        p_ids = torch.tensor([sp.encode(p, out_type=int)], dtype=torch.long)
        out_ids = model.generate(p_ids, max_new_tokens=24, temperature=0.0, eos_id=3)
        hit = bool(out_ids and out_ids[-1] == 3)
        if hit:
            eos_hits += 1
        rows.append({"id": pid, "category": cat, "prompt": prompt, "output": sp.decode(out_ids), "eos_stopped": hit})
    uniq = len({r["output"] for r in rows})
    return rows, uniq, round(eos_hits / len(rows), 3)


def main() -> None:
    # 1. Strict preflight verification
    assert file_sha256(EXP05_BEST) == EXP05_BEST_SHA, "EXP05 best.pt SHA mismatch!"
    assert file_sha256(TOK3_PATH) == TOK3_SHA, "Tokenizer v3 SHA mismatch!"
    assert file_sha256(RAW_DOLLY) == RAW_DOLLY_SHA, "Raw Dolly SHA mismatch!"

    ds_dir = INFERENCE_DIR / "experiments" / "exp10" / "dataset"
    train_items = [json.loads(l) for l in (ds_dir / "train.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    val_items = [json.loads(l) for l in (ds_dir / "val.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    test_items = [json.loads(l) for l in (ds_dir / "test.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(train_items) == 2000 and len(val_items) == 176 and len(test_items) == 178

    ram_before = avail_ram_mb()
    if ram_before < 400:
        raise RuntimeError(f"Insufficient RAM: {ram_before} MiB < 400 MiB")

    sp3 = load_tokenizer(str(TOK3_PATH))
    ckpt_dir = INFERENCE_DIR / "experiments" / "exp10" / "checkpoints"

    # 2. Controlled SFT training (1,000 steps, lr=1e-4, seed=42, CPU-only)
    summary = run_sft(
        base_checkpoint_path=str(EXP05_BEST),
        tokenizer=sp3,
        tokenizer_sha256=TOK3_SHA,
        examples=train_items,
        output_dir=str(ckpt_dir),
        max_steps=1000,
        learning_rate=1e-4,
        seed=42,
        eos_id=3,
        cancel_check=lambda: avail_ram_mb() < 400,
    )
    ram_after = avail_ram_mb()

    best10 = ckpt_dir / "best.pt"
    out = {
        "experiment_id": "exp10",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "licence": "CC BY-SA 3.0 (databricks/databricks-dolly-15k)",
        "ram_before_mb": ram_before,
        "ram_after_mb": ram_after,
        "training_summary": summary,
        "best_checkpoint_sha256": file_sha256(best10),
        "sft_loss_exp05_val": eval_sft_loss(EXP05_BEST, sp3, val_items),
        "sft_loss_exp05_test": eval_sft_loss(EXP05_BEST, sp3, test_items),
        "sft_loss_exp10_val": eval_sft_loss(best10, sp3, val_items),
        "sft_loss_exp10_test": eval_sft_loss(best10, sp3, test_items),
    }

    r5, u5, e5 = run_12_prompts(EXP05_BEST, sp3)
    r10, u10, e10 = run_12_prompts(best10, sp3)
    out["bench_exp05"] = {"unique_outputs": u5, "eos_stop_rate": e5, "samples": r5[:6]}
    out["bench_exp10"] = {"unique_outputs": u10, "eos_stop_rate": e10, "samples": r10[:6]}

    raw_json = json.dumps(out, indent=2)
    (INFERENCE_DIR.parent.parent / "NOVA_PHASE_10_9_5_EXP10_METRICS.json").write_text(raw_json, encoding="utf-8")
    print(raw_json)


if __name__ == "__main__":
    main()
