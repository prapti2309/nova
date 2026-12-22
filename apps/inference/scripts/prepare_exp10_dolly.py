"""Phase 10.9.4: Prepare databricks-dolly-15k subset for EXP10 SFT (max_seq_len=64, Tokenizer v3)."""
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path

INFERENCE_DIR = Path(__file__).resolve().parents[1]
if str(INFERENCE_DIR) not in sys.path:
    sys.path.insert(0, str(INFERENCE_DIR))

from training.tokenizer import file_sha256, load_tokenizer

RAW_FILE = INFERENCE_DIR / "experiments" / "exp10" / "raw" / "databricks-dolly-15k.jsonl"
OUT_DIR = INFERENCE_DIR / "experiments" / "exp10" / "dataset"
TOK3_PATH = INFERENCE_DIR / "experiments" / "exp05" / "tokenizer" / "tok.model"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sp3 = load_tokenizer(str(TOK3_PATH))

    raw_count = 0
    seen = set()
    kept = []
    cats = Counter()

    for line in RAW_FILE.read_text(encoding="utf-8").splitlines():
        raw_count += 1
        obj = json.loads(line)
        inst = (obj.get("instruction") or "").strip()
        resp = (obj.get("response") or "").strip()
        ctx = (obj.get("context") or "").strip()
        cat = (obj.get("category") or "unknown").strip()
        if ctx or not inst or not resp:
            continue
        key = (inst.lower(), resp.lower())
        if key in seen:
            continue
        # Ensure prompt + response + EOS fits cleanly inside max_seq_len=64
        p_ids = sp3.encode(f"User: {inst}\nAssistant: ", out_type=int)
        r_ids = sp3.encode(resp, out_type=int) + [3]
        if len(p_ids) + len(r_ids) > 64 or len(r_ids) < 2:
            continue
        seen.add(key)
        kept.append({"user": inst, "assistant": resp, "category": cat, "tokens": len(p_ids) + len(r_ids)})
        cats[cat] += 1

    rng = random.Random(42)
    rng.shuffle(kept)

    n = len(kept)
    n_tr = int(n * 0.85)
    n_va = int(n * 0.075)
    splits = {
        "train": kept[:n_tr],
        "val": kept[n_tr : n_tr + n_va],
        "test": kept[n_tr + n_va :],
    }

    split_meta = {}
    for name, items in splits.items():
        fp = OUT_DIR / f"{name}.jsonl"
        fp.write_text("\n".join(json.dumps(x) for x in items) + "\n", encoding="utf-8")
        split_meta[name] = {
            "count": len(items),
            "tokens": sum(x["tokens"] for x in items),
            "bytes": fp.stat().st_size,
            "sha256": file_sha256(fp),
        }

    manifest = {
        "dataset_id": "nova-exp10-dolly15k-fit64",
        "source": "databricks/databricks-dolly-15k",
        "source_url": "https://huggingface.co/datasets/databricks/databricks-dolly-15k",
        "licence": "CC BY-SA 3.0",
        "raw_bytes": RAW_FILE.stat().st_size,
        "raw_sha256": file_sha256(RAW_FILE),
        "raw_records": raw_count,
        "kept_fit64_unique": n,
        "unique_responses": len({x["assistant"] for x in kept}),
        "categories": dict(cats.most_common()),
        "tokenizer_v3_sha256": file_sha256(TOK3_PATH),
        "splits": split_meta,
    }
    raw_json = json.dumps(manifest, indent=2)
    (OUT_DIR / "dataset_manifest.json").write_text(raw_json, encoding="utf-8")
    print(raw_json)


if __name__ == "__main__":
    main()
