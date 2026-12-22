"""PDF RAG evaluation (08E.1) with real pypdf extraction and page_number citations.

Preserves EXP01, 08D, 08D.2, 08E, and production defaults unchanged.
"""
import hashlib
import json
import tempfile
import time
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.models.schema import Document, DocumentChunk, User
from app.services.document_service import (
    chunk_pages,
    extract_pages,
    index_document_embeddings,
    retrieve_chunks,
    retrieve_semantic_chunks,
    validate_signature,
)
from app.services.embedding_service import get_embedder
from app.services.rag_service import assemble_rag_context


def _make_text_pdf(pages_text: list[str]) -> bytes:
    """Build a minimal valid selectable-text PDF (PDF 1.4, Helvetica) in pure Python."""
    objs: list[bytes] = []
    # 1: Catalog, 2: Pages, 3: Font
    kids_refs = []
    page_obj_ids = []
    next_id = 4
    content_entries = []
    for txt in pages_text:
        safe = txt.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream = f"BT /F1 12 Tf 72 720 Td ({safe}) Tj ET".encode("latin-1", errors="replace")
        pid = next_id
        cid = next_id + 1
        next_id += 2
        page_obj_ids.append(pid)
        kids_refs.append(f"{pid} 0 R")
        content_entries.append((pid, cid, stream))

    objs.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    objs.append(f"2 0 obj\n<< /Type /Pages /Kids [{' '.join(kids_refs)}] /Count {len(pages_text)} >>\nendobj\n".encode())
    objs.append(b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n")

    for pid, cid, stream in content_entries:
        objs.append(f"{pid} 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {cid} 0 R >>\nendobj\n".encode())
        objs.append(f"{cid} 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream\nendobj\n")

    buf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for o in objs:
        offsets.append(len(buf))
        buf.extend(o)
    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode())
    buf.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode())
    return bytes(buf)


PDF_DOCS = [
    ("p01_transformer.pdf", ["N.O.V.A. uses RMSNorm and RoPE in a causal decoder-only Transformer.", "Page two describes SwiGLU feed-forward layers and 2048 context length."]),
    ("p02_security.pdf", ["Multi-factor authentication protects user accounts from unauthorized login."]),
    ("p03_refunds.pdf", ["Customers may return eligible items within thirty days for a full refund."]),
    ("p04_finance.pdf", ["Compound interest earns returns on both principal and accumulated interest."]),
    ("p05_biology.pdf", ["Photosynthesis converts sunlight and water into glucose in chloroplasts."]),
    ("p06_physics.pdf", ["Newton second law defines net force as mass multiplied by acceleration."]),
    ("p07_math.pdf", ["A derivative measures the instantaneous rate of change of a function."]),
    ("p08_history.pdf", ["The Suez Canal opened in 1869 shortening Europe to Asia shipping."]),
    ("p09_geography.pdf", ["Mount Everest in the Himalayas is the tallest peak above sea level."]),
    ("p10_legal.pdf", ["Patents grant exclusive rights over novel inventions for a limited term."]),
    ("p11_ops.pdf", ["Readiness probes check dependencies while liveness probes check process health."]),
    ("p12_hr.pdf", ["Staff may work remotely up to three days weekly with manager approval."]),
]

QUERIES = [
    ("What feed-forward layer is on page two of the N.O.V.A. architecture?", "p01_transformer.pdf", 2),
    ("How to prevent unauthorized account logins?", "p02_security.pdf", 1),
    ("How long do buyers have to get money back?", "p03_refunds.pdf", 1),
    ("Interest accumulated on previous interest", "p04_finance.pdf", 1),
    ("How plants create glucose from light", "p05_biology.pdf", 1),
    ("Force equals mass times acceleration", "p06_physics.pdf", 1),
    ("Instantaneous slope of a function", "p07_math.pdf", 1),
    ("Canal shortening Europe Asia maritime trade", "p08_history.pdf", 1),
    ("Highest mountain above sea level", "p09_geography.pdf", 1),
    ("Exclusive legal rights for inventions", "p10_legal.pdf", 1),
    ("Difference between readiness and liveness probes", "p11_ops.pdf", 1),
    ("Remote work days allowed per week", "p12_hr.pdf", 1),
    # 6 unanswerable
    ("How to bake chocolate chip cookies", None, None),
    ("Best acoustic guitar tuning tips", None, None),
    ("Capital city of Mars", None, None),
    ("How to knit a winter scarf", None, None),
    ("Offside rule in football", None, None),
    ("Replacing a bicycle inner tube", None, None),
]


def _score(runs: list[tuple[str | None, int | None, list[dict]]], k: int = 3) -> dict:
    ans = [(ef, ep, r) for ef, ep, r in runs if ef is not None]
    unans = [r for ef, _, r in runs if ef is None]
    hits = 0
    page_exact = 0
    rr = 0.0
    for ef, ep, res in ans:
        top = res[:k]
        names = [x["filename"] for x in top]
        if ef in names:
            hits += 1
            idx = names.index(ef)
            rr += 1.0 / (idx + 1)
            if top[idx]["page_number"] == ep:
                page_exact += 1
    no_res = sum(1 for r in unans if len(r) == 0)
    return {
        f"hit_rate@{k}": round(hits / len(ans), 4),
        f"page_citation_accuracy@{k}": round(page_exact / len(ans), 4),
        f"mrr@{k}": round(rr / len(ans), 4),
        "unanswerable_no_result_accuracy": round(no_res / len(unans), 4),
        "unanswerable_fpr": round(1.0 - no_res / len(unans), 4),
    }


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="nova_eval08e1_"))
    eng = create_engine("sqlite:///" + (tmp / "eval08e1.db").as_posix(), connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    db = sessionmaker(bind=eng)()

    u = User(full_name="Eval08E1", email="eval08e1@nova.dev", password_hash="x")
    db.add(u)
    db.flush()
    uid = u.id

    t0 = time.monotonic()
    emb = get_embedder()
    emb.embed_texts(["warmup"])
    warm_load_s = round(time.monotonic() - t0, 3)

    manifest = []
    t_pipe0 = time.monotonic()
    for fname, page_list in PDF_DOCS:
        data = _make_text_pdf(page_list)
        assert validate_signature(".pdf", data)
        pages, pcount = extract_pages(".pdf", data)
        assert pcount == len(page_list)
        chunks = chunk_pages(pages)
        doc = Document(user_id=uid, object_key=f"{uid}/{fname}", filename=fname, detected_format="pdf", size_bytes=len(data), page_count=pcount, status="ready")
        db.add(doc)
        db.flush()
        rows = [DocumentChunk(document_id=doc.id, chunk_index=i + 1, page_number=pn, text=ct) for i, (pn, ct) in enumerate(chunks)]
        db.add_all(rows)
        db.flush()
        index_document_embeddings(db, doc, rows, emb)
        manifest.append({"filename": fname, "pages": pcount, "sha256": hashlib.sha256(data).hexdigest(), "chunks": len(rows)})
    db.commit()
    pipeline_s = round(time.monotonic() - t_pipe0, 3)

    q_vecs = [emb.embed_texts([q])[0] for q, _, _ in QUERIES]
    kw_runs = [(ef, ep, retrieve_chunks(db, uid, None, "library", q, top_k=5)) for q, ef, ep in QUERIES]
    sem_results = {}
    for th in (0.25, 0.30, 0.35):
        runs = [
            (ef, ep, retrieve_semantic_chunks(db, uid, None, "library", qv, top_k=5, min_score=th, expected_model_name=emb.model_name))
            for (_, ef, ep), qv in zip(QUERIES, q_vecs)
        ]
        sem_results[f"{th:.2f}"] = _score(runs, k=3)

    # Verify page-2 citation preserved in context assembly
    hits_p2 = retrieve_semantic_chunks(db, uid, None, "library", q_vecs[0], top_k=3, min_score=0.25, expected_model_name=emb.model_name)
    ctx, sources = assemble_rag_context(hits_p2, max_chars=2400)
    assert 'page="2"' in ctx and sources[0]["page_number"] == 2

    report = {
        "evaluation_id": "rag_eval_08e1",
        "pdf_documents": len(PDF_DOCS),
        "queries_total": len(QUERIES),
        "model": emb.model_name,
        "dimension": 384,
        "timing": {"warm_load_s": warm_load_s, "extract_chunk_index_12_pdf_s": pipeline_s},
        "keyword_k3": _score(kw_runs, k=3),
        "semantic_k3": sem_results,
        "page_2_citation_verified": True,
        "manifest": manifest,
    }
    out_dir = Path("evaluations/rag_eval_08e1")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    db.close()
    print(json.dumps({"timing": report["timing"], "keyword_k3": report["keyword_k3"], "semantic_k3": sem_results}, indent=2))


if __name__ == "__main__":
    main()
