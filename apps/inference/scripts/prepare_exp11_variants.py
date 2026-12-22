"""Phase 10.9.7: Prepare 3 controlled EXP11 Dolly-15k dataset variants (no training)."""
import json
import random
import sys
from collections import Counter
from pathlib import Path

INFERENCE_DIR = Path(__file__).resolve().parents[1]
if str(INFERENCE_DIR) not in sys.path:
    sys.path.insert(0, str(INFERENCE_DIR))

from training.tokenizer import file_sha256, load_tokenizer

TOK3 = INFERENCE_DIR / "experiments" / "exp05" / "tokenizer" / "tok.model"
EXP10_BEST = INFERENCE_DIR / "experiments" / "exp10" / "checkpoints" / "best.pt"
EXP10_DS = INFERENCE_DIR / "experiments" / "exp10" / "dataset" / "train.jsonl"
OUT_DIR = INFERENCE_DIR / "experiments" / "exp11" / "datasets"


def analyze(name: str, items: list[dict], sp, path: Path) -> dict:
    path.write_text("\n".join(json.dumps(x) for x in items) + "\n", encoding="utf-8")
    r_lens = [len(sp.encode(x["assistant"], out_type=int)) for x in items]
    cats = Counter(x["category"] for x in items)
    uniq_r = len({x["assistant"].strip().lower() for x in items})
    return {
        "variant": name,
        "count": len(items),
        "unique_responses": uniq_r,
        "total_tokens": sum(x["tokens"] for x in items),
        "resp_tok_mean": round(sum(r_lens) / len(r_lens), 2),
        "pct_below_5_tok": round(sum(1 for l in r_lens if l < 5) / len(r_lens) * 100, 1),
        "pct_below_10_tok": round(sum(1 for l in r_lens if l < 10) / len(r_lens) * 100, 1),
        "categories": dict(cats.most_common()),
        "sha256": file_sha256(path),
    }


def main() -> None:
    assert file_sha256(EXP10_BEST) == "f9dcea98b2144a16b5d0884a0930d1915f26f754d24173b8c4fceb9abbce0fa1"
    assert file_sha256(TOK3) == "77142467a0d63ff95e572755739ef8e3a9b2ef097c5e7c7109f2597c4d971a3a"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sp = load_tokenizer(str(TOK3))

    var_a = [json.loads(l) for l in EXP10_DS.read_text(encoding="utf-8").splitlines() if l.strip()]
    var_b = [x for x in var_a if x["category"] != "classification"]

    cls_items = [x for x in var_a if x["category"] == "classification"]
    rng = random.Random(42)
    cls_cap = rng.sample(cls_items, min(150, len(cls_items)))
    var_c = list(var_b) + cls_cap
    rng.shuffle(var_c)

    out = {
        "variant_a": analyze("A_original", var_a, sp, OUT_DIR / "variant_a.jsonl"),
        "variant_b": analyze("B_no_classification", var_b, sp, OUT_DIR / "variant_b.jsonl"),
        "variant_c": analyze("C_balanced_cap150", var_c, sp, OUT_DIR / "variant_c.jsonl"),
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
