"""Phase 10.7.1: Real deterministic capability benchmark on EXP04 vs EXP05 (12 fixed prompts)."""
import json
import sys
import time
from pathlib import Path

import torch

INFERENCE_DIR = Path(__file__).resolve().parents[1]
if str(INFERENCE_DIR) not in sys.path:
    sys.path.insert(0, str(INFERENCE_DIR))

from app.model import NovaTransformer, TransformerConfig
from training.tokenizer import load_tokenizer
from training.train import load_checkpoint

PROMPTS = [
    ("A1", "language_generation", "Once upon a time in a quiet valley,"),
    ("A2", "language_generation", "The weather turned cold and the wind"),
    ("B1", "conversational", "Hello! How are you doing today?"),
    ("B2", "conversational", "Thank you for explaining that clearly."),
    ("C1", "instruction", "List three primary colors."),
    ("C2", "instruction", "Answer in one word: what color is the sky?"),
    ("D1", "technical", "A Python function starts with the keyword"),
    ("D2", "technical", "def add(a, b):"),
    ("E1", "context", "Sarah has a red bike. What color is Sarah's bike?"),
    ("E2", "context", "The box holds five apples. How many apples are in the box?"),
    ("F1", "stability_repeat", "The The The The"),
    ("F2", "stability_chars", "Status: OK! #42 (test) - ready?"),
]


def bigram_repeat_ratio(ids: list[int]) -> float:
    if len(ids) < 2:
        return 0.0
    bg = [(ids[i], ids[i + 1]) for i in range(len(ids) - 1)]
    return round(1.0 - (len(set(bg)) / len(bg)), 4)


def run_model(label: str, ckpt_path: Path, tok_path: Path) -> list[dict]:
    sp = load_tokenizer(str(tok_path))
    ck = load_checkpoint(str(ckpt_path))
    cfg = TransformerConfig(**ck["model_config"])
    model = NovaTransformer(cfg)
    model.load_state_dict(ck["model_state"])
    model.eval()

    rows = []
    for pid, cat, prompt in PROMPTS:
        t0 = time.monotonic()
        p_ids = torch.tensor([sp.encode(prompt, out_type=int)], dtype=torch.long)
        out_ids = model.generate(p_ids, max_new_tokens=32, temperature=0.0, eos_id=3)
        lat = round(time.monotonic() - t0, 3)
        term = "eos" if (out_ids and out_ids[-1] == 3) else "max_tokens"
        rows.append(
            {
                "model": label,
                "id": pid,
                "category": cat,
                "prompt": prompt,
                "output": sp.decode(out_ids),
                "tokens": len(out_ids),
                "latency_s": lat,
                "termination": term,
                "unk_count": sum(1 for i in out_ids if i == 1),
                "bigram_repeat_ratio": bigram_repeat_ratio(out_ids),
            }
        )
    return rows


def main() -> None:
    r4 = run_model(
        "EXP04",
        INFERENCE_DIR / "experiments" / "exp04" / "checkpoints" / "best.pt",
        INFERENCE_DIR / "experiments" / "exp02" / "tokenizer" / "tok.model",
    )
    r5 = run_model(
        "EXP05",
        INFERENCE_DIR / "experiments" / "exp05" / "checkpoints" / "best.pt",
        INFERENCE_DIR / "experiments" / "exp05" / "tokenizer" / "tok.model",
    )
    all_rows = r4 + r5
    out_jsonl = INFERENCE_DIR.parent.parent / "NOVA_PHASE_10_7_1_BENCHMARK_OUTPUTS.jsonl"
    out_jsonl.write_text("\n".join(json.dumps(r) for r in all_rows) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "exp04_avg_repeat": round(sum(r["bigram_repeat_ratio"] for r in r4) / len(r4), 4),
                "exp04_total_unk": sum(r["unk_count"] for r in r4),
                "exp05_avg_repeat": round(sum(r["bigram_repeat_ratio"] for r in r5) / len(r5), 4),
                "exp05_total_unk": sum(r["unk_count"] for r in r5),
                "samples_exp05": r5[:4],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
