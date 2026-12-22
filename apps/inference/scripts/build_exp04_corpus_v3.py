"""Build strictly document-isolated EXP04 corpus_v3 (7 independent public-domain works: 3 train / 2 val / 2 test)."""
import json
import re
import sys
from pathlib import Path

INFERENCE_DIR = Path(__file__).resolve().parents[1]
if str(INFERENCE_DIR) not in sys.path:
    sys.path.insert(0, str(INFERENCE_DIR))

from training.tokenizer import file_sha256, load_tokenizer

SPLIT_PLAN = {
    "train": [
        ("pg11_alice.txt", "Alice's Adventures in Wonderland", "Lewis Carroll", "https://www.gutenberg.org/cache/epub/11/pg11.txt"),
        ("pg132_artofwar.txt", "The Art of War", "Sun Tzu (trans. Lionel Giles)", "https://www.gutenberg.org/cache/epub/132/pg132.txt"),
        ("pg16_peterpan.txt", "Peter Pan", "J. M. Barrie", "https://www.gutenberg.org/cache/epub/16/pg16.txt"),
    ],
    "val": [
        ("pg1952_wallpaper.txt", "The Yellow Wallpaper", "Charlotte Perkins Gilman", "https://www.gutenberg.org/cache/epub/1952/pg1952.txt"),
        ("pg43_jekyll.txt", "The Strange Case of Dr. Jekyll and Mr. Hyde", "Robert Louis Stevenson", "https://www.gutenberg.org/cache/epub/43/pg43.txt"),
    ],
    "test": [
        ("pg21_aesop.txt", "Aesop's Fables", "Aesop (trans. V. S. Vernon Jones)", "https://www.gutenberg.org/cache/epub/21/pg21.txt"),
        ("pg2814_dubliners.txt", "Dubliners", "James Joyce", "https://www.gutenberg.org/cache/epub/2814/pg2814.txt"),
    ],
}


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
    raw_dir = INFERENCE_DIR / "experiments" / "exp04" / "corpus_v3" / "raw"
    out_dir = INFERENCE_DIR / "experiments" / "exp04" / "corpus_v3"
    tok_path = INFERENCE_DIR / "experiments" / "exp02" / "tokenizer" / "tok.model"
    sp = load_tokenizer(str(tok_path))

    splits_manifest = {}
    split_para_sets = {}
    split_doc_sets = {}

    for split_name, docs in SPLIT_PLAN.items():
        paras_all = []
        seen_local = set()
        doc_records = []
        for fname, title, author, url in docs:
            fp = raw_dir / fname
            body = clean_gutenberg(fp.read_text(encoding="utf-8-sig", errors="ignore"))
            raw_paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", body)]
            kept = 0
            for p in raw_paras:
                if len(p) < 30:
                    continue
                np = normalize_typo(p)
                k = np.lower()
                if k in seen_local:
                    continue
                seen_local.add(k)
                paras_all.append(np)
                kept += 1
                if kept >= 120:
                    break
            doc_records.append(
                {
                    "file": fname,
                    "title": title,
                    "author": author,
                    "source_url": url,
                    "licence": "Public Domain (Project Gutenberg)",
                    "raw_bytes": fp.stat().st_size,
                    "raw_sha256": file_sha256(fp),
                    "paragraphs_kept": kept,
                }
            )

        out_file = out_dir / f"{split_name}.txt"
        out_file.write_text("\n\n".join(paras_all) + "\n", encoding="utf-8")
        ids = sp.encode(out_file.read_text(encoding="utf-8"), out_type=int)
        unk = sum(1 for i in ids if i == 1)

        split_para_sets[split_name] = {p.lower() for p in paras_all}
        split_doc_sets[split_name] = {d[0] for d in docs}
        splits_manifest[split_name] = {
            "documents": doc_records,
            "paragraphs": len(paras_all),
            "bytes": out_file.stat().st_size,
            "sha256": file_sha256(out_file),
            "tokens": len(ids),
            "unk_tokens": unk,
            "unk_rate": round(unk / max(1, len(ids)), 6),
        }

    # Verify strict document & paragraph isolation
    doc_overlap = (
        len(split_doc_sets["train"] & split_doc_sets["val"])
        + len(split_doc_sets["train"] & split_doc_sets["test"])
        + len(split_doc_sets["val"] & split_doc_sets["test"])
    )
    para_overlap = (
        len(split_para_sets["train"] & split_para_sets["val"])
        + len(split_para_sets["train"] & split_para_sets["test"])
        + len(split_para_sets["val"] & split_para_sets["test"])
    )
    assert doc_overlap == 0, f"Document overlap detected: {doc_overlap}"
    assert para_overlap == 0, f"Paragraph overlap detected: {para_overlap}"

    manifest = {
        "dataset_id": "nova-exp04-corpus-v3-doc-isolated-7sources",
        "licence": "Public Domain (Project Gutenberg)",
        "contains_user_data": False,
        "tokenizer_sha256": file_sha256(tok_path),
        "vocab_size": sp.get_piece_size(),
        "document_overlap_count": doc_overlap,
        "paragraph_overlap_count": para_overlap,
        "total_tokens": sum(v["tokens"] for v in splits_manifest.values()),
        "splits": splits_manifest,
    }
    raw_json = json.dumps(manifest, indent=2)
    (out_dir / "dataset_manifest.json").write_text(raw_json, encoding="utf-8")
    (INFERENCE_DIR.parent.parent / "NOVA_PHASE_10_6_10_CORPUS_MANIFEST.json").write_text(raw_json, encoding="utf-8")
    print(raw_json)


if __name__ == "__main__":
    main()
