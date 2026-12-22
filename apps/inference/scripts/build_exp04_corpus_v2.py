"""Build versioned EXP04 corpus_v2 from 5 public-domain Project Gutenberg works."""
import json
import re
import sys
from pathlib import Path

INFERENCE_DIR = Path(__file__).resolve().parents[1]
if str(INFERENCE_DIR) not in sys.path:
    sys.path.insert(0, str(INFERENCE_DIR))

from training.tokenizer import file_sha256, load_tokenizer


def clean_gutenberg(txt: str) -> str:
    s = txt.find("*** START OF THE PROJECT GUTENBERG EBOOK")
    e = txt.find("*** END OF THE PROJECT GUTENBERG EBOOK")
    if s != -1 and e != -1:
        txt = txt[txt.find("\n", s) + 1 : e]
    return txt.strip()


def normalize_typo(txt: str) -> str:
    return (
        txt.replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("_", "")
    )


def main() -> None:
    raw_dir = INFERENCE_DIR / "experiments" / "exp04" / "corpus_v2" / "raw"
    out_dir = INFERENCE_DIR / "experiments" / "exp04" / "corpus_v2"
    tok_path = INFERENCE_DIR / "experiments" / "exp02" / "tokenizer" / "tok.model"
    sp = load_tokenizer(str(tok_path))

    sources = []
    all_paras_raw = []
    all_paras_norm = []
    seen = set()

    for fp in sorted(raw_dir.glob("*.txt")):
        body = clean_gutenberg(fp.read_text(encoding="utf-8-sig", errors="ignore"))
        paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", body)]
        kept = 0
        for p in paras:
            if len(p) < 30:
                continue
            k = p.lower()
            if k in seen:
                continue
            seen.add(k)
            all_paras_raw.append(p)
            all_paras_norm.append(normalize_typo(p))
            kept += 1
            if kept >= 120:
                break
        sources.append(
            {
                "file": fp.name,
                "raw_bytes": fp.stat().st_size,
                "raw_sha256": file_sha256(fp),
                "paragraphs_kept": kept,
            }
        )

    ids_raw = sp.encode("\n\n".join(all_paras_raw), out_type=int)
    ids_norm = sp.encode("\n\n".join(all_paras_norm), out_type=int)
    unk_raw = sum(1 for i in ids_raw if i == 1)
    unk_norm = sum(1 for i in ids_norm if i == 1)

    n = len(all_paras_norm)
    n_tr = int(n * 0.85)
    n_va = int(n * 0.075)
    tr_p, va_p, te_p = all_paras_norm[:n_tr], all_paras_norm[n_tr : n_tr + n_va], all_paras_norm[n_tr + n_va :]

    def write_split(name: str, items: list[str]) -> dict:
        p = out_dir / name
        p.write_text("\n\n".join(items) + "\n", encoding="utf-8")
        ids = sp.encode(p.read_text(encoding="utf-8"), out_type=int)
        unk = sum(1 for i in ids if i == 1)
        return {
            "paragraphs": len(items),
            "bytes": p.stat().st_size,
            "sha256": file_sha256(p),
            "tokens": len(ids),
            "unk_tokens": unk,
            "unk_rate": round(unk / max(1, len(ids)), 6),
        }

    manifest = {
        "dataset_id": "nova-exp04-corpus-v2-5sources-pd",
        "licence": "Public Domain (Project Gutenberg)",
        "contains_user_data": False,
        "tokenizer_sha256": file_sha256(tok_path),
        "source_count": len(sources),
        "sources": sources,
        "unique_paragraphs": n,
        "unk_before_normalization": {
            "tokens": len(ids_raw),
            "unk_tokens": unk_raw,
            "unk_rate": round(unk_raw / max(1, len(ids_raw)), 6),
        },
        "unk_after_normalization": {
            "tokens": len(ids_norm),
            "unk_tokens": unk_norm,
            "unk_rate": round(unk_norm / max(1, len(ids_norm)), 6),
        },
        "splits": {
            "train": write_split("train.txt", tr_p),
            "val": write_split("val.txt", va_p),
            "test": write_split("test.txt", te_p),
        },
    }
    manifest["total_tokens"] = sum(v["tokens"] for v in manifest["splits"].values())
    raw_json = json.dumps(manifest, indent=2)
    (out_dir / "dataset_manifest.json").write_text(raw_json, encoding="utf-8")
    (INFERENCE_DIR.parent.parent / "NOVA_PHASE_10_6_8_REVISED_DATASET_MANIFEST.json").write_text(raw_json, encoding="utf-8")
    print(raw_json)


if __name__ == "__main__":
    main()
