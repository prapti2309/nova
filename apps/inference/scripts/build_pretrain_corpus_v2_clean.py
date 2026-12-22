"""Phase 10.10.2: Build NOVA_PRETRAIN_CORPUS_V2_CLEAN excluding all 354 EXP10 val/test Dolly records."""
import json
import re
import sys
from pathlib import Path

INFERENCE_DIR = Path(__file__).resolve().parents[1]
if str(INFERENCE_DIR) not in sys.path:
    sys.path.insert(0, str(INFERENCE_DIR))

from training.tokenizer import file_sha256, load_tokenizer

TOK3 = INFERENCE_DIR / "experiments" / "exp05" / "tokenizer" / "tok.model"
TOK3_SHA = "77142467a0d63ff95e572755739ef8e3a9b2ef097c5e7c7109f2597c4d971a3a"
GUT_RAW = INFERENCE_DIR / "experiments" / "exp04" / "corpus_v3" / "raw"
DOLLY_RAW = INFERENCE_DIR / "experiments" / "exp10" / "raw" / "databricks-dolly-15k.jsonl"
EXP10_DS = INFERENCE_DIR / "experiments" / "exp10" / "dataset"
OUT_DIR = INFERENCE_DIR / "experiments" / "pretrain_corpus_v2_clean"

TRAIN_GUT = ["pg11_alice.txt", "pg132_artofwar.txt", "pg16_peterpan.txt", "pg21_aesop.txt", "pg2814_dubliners.txt"]
VAL_GUT = ["pg1952_wallpaper.txt"]
TEST_GUT = ["pg43_jekyll.txt"]


def clean_gutenberg(txt: str) -> str:
    s = txt.find("*** START OF THE PROJECT GUTENBERG EBOOK")
    e = txt.find("*** END OF THE PROJECT GUTENBERG EBOOK")
    if s != -1 and e != -1:
        txt = txt[txt.find("\n", s) + 1 : e]
    return re.sub(r"\n{3,}", "\n\n", txt.strip())


def main() -> None:
    assert file_sha256(TOK3) == TOK3_SHA
    sp = load_tokenizer(str(TOK3))
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Load exact 354 held-out EXP10 val + test keys
    excluded_keys = set()
    for name in ("val.jsonl", "test.jsonl"):
        for line in (EXP10_DS / name).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            o = json.loads(line)
            excluded_keys.add((o["user"].strip(), o["assistant"].strip()))

    # Filter Dolly-15k records strictly BEFORE splitting
    dolly_raw = [json.loads(l) for l in DOLLY_RAW.read_text(encoding="utf-8").splitlines() if l.strip()]
    dolly_clean = []
    removed_count = 0
    for o in dolly_raw:
        inst = (o.get("instruction") or "").strip()
        resp = (o.get("response") or "").strip()
        if not inst or not resp:
            continue
        if (inst, resp) in excluded_keys:
            removed_count += 1
            continue
        dolly_clean.append(f"Question: {inst}\nAnswer: {resp}")

    n = len(dolly_clean)
    tr_chunks = [clean_gutenberg((GUT_RAW / f).read_text(encoding="utf-8-sig", errors="ignore")) for f in TRAIN_GUT]
    va_chunks = [clean_gutenberg((GUT_RAW / f).read_text(encoding="utf-8-sig", errors="ignore")) for f in VAL_GUT]
    te_chunks = [clean_gutenberg((GUT_RAW / f).read_text(encoding="utf-8-sig", errors="ignore")) for f in TEST_GUT]

    tr_chunks.append("\n\n".join(dolly_clean[: int(n * 0.90)]))
    va_chunks.append("\n\n".join(dolly_clean[int(n * 0.90) : int(n * 0.95)]))
    te_chunks.append("\n\n".join(dolly_clean[int(n * 0.95) :]))

    splits = {}
    total_tok = 0
    split_texts = {}
    for name, parts in [("train", tr_chunks), ("val", va_chunks), ("test", te_chunks)]:
        txt = "\n\n".join(parts) + "\n"
        split_texts[name] = txt
        fp = OUT_DIR / f"{name}.txt"
        fp.write_text(txt, encoding="utf-8")
        ids = sp.encode(txt, out_type=int)
        total_tok += len(ids)
        splits[name] = {
            "bytes": fp.stat().st_size,
            "tokens": len(ids),
            "unk_tokens": sum(1 for i in ids if i == 1),
            "sha256": file_sha256(fp),
        }

    # Independent zero-leakage verification across ALL 3 splits
    leak_hits = {}
    for name, txt in split_texts.items():
        blocks = set(txt.split("\n\n"))
        hits = sum(1 for u, a in excluded_keys if f"Question: {u}\nAnswer: {a}" in blocks)
        leak_hits[name] = hits
        assert hits == 0, f"Leakage detected in {name}: {hits}"

    manifest = {
        "corpus_id": "NOVA_PRETRAIN_CORPUS_V2_CLEAN",
        "excluded_unique_heldout_keys": len(excluded_keys),
        "dolly_records_removed": removed_count,
        "dolly_records_retained": n,
        "tokenizer_v3_sha256": TOK3_SHA,
        "total_tokens": total_tok,
        "leakage_hits_after_rebuild": leak_hits,
        "splits": splits,
    }
    raw = json.dumps(manifest, indent=2)
    (OUT_DIR / "manifest.json").write_text(raw, encoding="utf-8")
    print(raw)


if __name__ == "__main__":
    main()
