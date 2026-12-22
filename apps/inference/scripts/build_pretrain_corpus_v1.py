"""Phase 10.10: Build NOVA_PRETRAIN_CORPUS_V1 from verified local PD Gutenberg works + Dolly-15k.

Zero training performed. Uses official Tokenizer v3 (77142467...).
Preserves strict document/source-level split isolation.
"""
import hashlib
import json
import re
import sys
import time
from pathlib import Path

INFERENCE_DIR = Path(__file__).resolve().parents[1]
if str(INFERENCE_DIR) not in sys.path:
    sys.path.insert(0, str(INFERENCE_DIR))

from training.tokenizer import file_sha256, load_tokenizer

TOK3 = INFERENCE_DIR / "experiments" / "exp05" / "tokenizer" / "tok.model"
TOK3_SHA = "77142467a0d63ff95e572755739ef8e3a9b2ef097c5e7c7109f2597c4d971a3a"
GUT_RAW = INFERENCE_DIR / "experiments" / "exp04" / "corpus_v3" / "raw"
DOLLY_RAW = INFERENCE_DIR / "experiments" / "exp10" / "raw" / "databricks-dolly-15k.jsonl"
OUT_DIR = INFERENCE_DIR / "experiments" / "pretrain_corpus_v1"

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
    t0 = time.monotonic()
    assert file_sha256(TOK3) == TOK3_SHA
    sp = load_tokenizer(str(TOK3))
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Full cleaned Gutenberg documents (not capped at 120 paragraphs!)
    tr_chunks = [clean_gutenberg((GUT_RAW / f).read_text(encoding="utf-8-sig", errors="ignore")) for f in TRAIN_GUT]
    va_chunks = [clean_gutenberg((GUT_RAW / f).read_text(encoding="utf-8-sig", errors="ignore")) for f in VAL_GUT]
    te_chunks = [clean_gutenberg((GUT_RAW / f).read_text(encoding="utf-8-sig", errors="ignore")) for f in TEST_GUT]

    # Add Dolly-15k instruction/Q&A text strictly into train/val/test deterministically (90 / 5 / 5)
    dolly_lines = []
    for line in DOLLY_RAW.read_text(encoding="utf-8").splitlines():
        o = json.loads(line)
        inst = (o.get("instruction") or "").strip()
        resp = (o.get("response") or "").strip()
        if inst and resp:
            dolly_lines.append(f"Question: {inst}\nAnswer: {resp}")
    n = len(dolly_lines)
    tr_chunks.append("\n\n".join(dolly_lines[: int(n * 0.90)]))
    va_chunks.append("\n\n".join(dolly_lines[int(n * 0.90) : int(n * 0.95)]))
    te_chunks.append("\n\n".join(dolly_lines[int(n * 0.95) :]))

    splits = {}
    total_tok = 0
    for name, parts in [("train", tr_chunks), ("val", va_chunks), ("test", te_chunks)]:
        txt = "\n\n".join(parts) + "\n"
        fp = OUT_DIR / f"{name}.txt"
        fp.write_text(txt, encoding="utf-8")
        ids = sp.encode(txt, out_type=int)
        unk = sum(1 for i in ids if i == 1)
        total_tok += len(ids)
        splits[name] = {
            "bytes": fp.stat().st_size,
            "tokens": len(ids),
            "unk_tokens": unk,
            "sha256": file_sha256(fp),
        }

    manifest = {
        "corpus_id": "NOVA_PRETRAIN_CORPUS_V1",
        "sources": {
            "gutenberg_pd": {"train": TRAIN_GUT, "val": VAL_GUT, "test": TEST_GUT, "licence": "Public Domain"},
            "dolly_15k": {"records": n, "licence": "CC BY-SA 3.0", "raw_sha256": file_sha256(DOLLY_RAW)},
        },
        "tokenizer_v3_sha256": TOK3_SHA,
        "vocab_size": sp.get_piece_size(),
        "total_tokens": total_tok,
        "elapsed_seconds": round(time.monotonic() - t0, 2),
        "splits": splits,
    }
    raw = json.dumps(manifest, indent=2)
    (OUT_DIR / "manifest.json").write_text(raw, encoding="utf-8")
    print(raw)


if __name__ == "__main__":
    main()
