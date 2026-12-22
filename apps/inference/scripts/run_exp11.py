"""Phase 10.9.8: Controlled EXP11 SFT on Variant C balanced Dolly-15k from EXP05 best.pt."""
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
EXP05_SHA = "e3acf458a19dac682f1568dbb60b5d546f24b4abb1cddf6285ac3aef3e654f6c"
TOK3 = INFERENCE_DIR / "experiments" / "exp05" / "tokenizer" / "tok.model"
TOK3_SHA = "77142467a0d63ff95e572755739ef8e3a9b2ef097c5e7c7109f2597c4d971a3a"
VAR_C = INFERENCE_DIR / "experiments" / "exp11" / "datasets" / "variant_c.jsonl"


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


def eval_sft_loss(ckpt_path: Path, sp, items: list[dict]) -> float:
    ck = load_checkpoint(str(ckpt_path), expected_tokenizer_sha256=TOK3_SHA)
    model = NovaTransformer(TransformerConfig(**ck["model_config"]))
    model.load_state_dict(ck["model_state"])
    model.eval()
    loss_sum = 0.0
    tok_sum = 0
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
            loss_sum += float(F.cross_entropy(model(x).reshape(-1, ck["model_config"]["vocab_size"]), y.reshape(-1), ignore_index=-100, reduction="sum").item())
            tok_sum += n
    return round(loss_sum / max(1, tok_sum), 6)


def main() -> None:
    assert file_sha256(EXP05_BEST) == EXP05_SHA
    assert file_sha256(TOK3) == TOK3_SHA
    items_c = [json.loads(l) for l in VAR_C.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(items_c) == 1584
    val_items = [json.loads(l) for l in (INFERENCE_DIR / "experiments" / "exp10" / "dataset" / "val.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    test_items = [json.loads(l) for l in (INFERENCE_DIR / "experiments" / "exp10" / "dataset" / "test.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

    ram_before = avail_ram_mb()
    if ram_before < 400:
        raise RuntimeError(f"Low RAM: {ram_before} MiB")

    sp = load_tokenizer(str(TOK3))
    ckpt_dir = INFERENCE_DIR / "experiments" / "exp11" / "checkpoints"
    summary = run_sft(
        base_checkpoint_path=str(EXP05_BEST),
        tokenizer=sp,
        tokenizer_sha256=TOK3_SHA,
        examples=items_c,
        output_dir=str(ckpt_dir),
        max_steps=1000,
        learning_rate=1e-4,
        seed=42,
        eos_id=3,
        cancel_check=lambda: avail_ram_mb() < 400,
    )
    ram_after = avail_ram_mb()

    best11 = ckpt_dir / "best.pt"
    ck11 = load_checkpoint(str(best11), expected_tokenizer_sha256=TOK3_SHA)
    m11 = NovaTransformer(TransformerConfig(**ck11["model_config"]))
    m11.load_state_dict(ck11["model_state"])
    m11.eval()

    rows = []
    eos_hits = 0
    for pid, cat, prompt in PROMPTS:
        p = f"User: {prompt}\nAssistant: "
        p_ids = torch.tensor([sp.encode(p, out_type=int)], dtype=torch.long)
        out_ids = m11.generate(p_ids, max_new_tokens=24, temperature=0.0, eos_id=3)
        hit = bool(out_ids and out_ids[-1] == 3)
        if hit:
            eos_hits += 1
        rows.append({"id": pid, "output": sp.decode(out_ids), "eos_stopped": hit})

    out = {
        "experiment_id": "exp11",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "variant_c_sha256": file_sha256(VAR_C),
        "best_checkpoint_sha256": file_sha256(best11),
        "ram_before_mb": ram_before,
        "ram_after_mb": ram_after,
        "training_summary": summary,
        "val_sft_loss": eval_sft_loss(best11, sp, val_items),
        "test_sft_loss": eval_sft_loss(best11, sp, test_items),
        "unique_outputs": len({r["output"] for r in rows}),
        "eos_stop_rate": round(eos_hits / len(rows), 3),
        "samples": rows[:6],
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
