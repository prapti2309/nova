"""Real-document RAG evaluation (08E) using the actual extraction -> chunking -> embedding -> retrieval pipeline.

Preserves EXP01, 08D, 08D.2, and production defaults unchanged.
"""
import hashlib
import io
import json
import tempfile
import time
import zipfile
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

DOCS = [
    ("01_transformer.docx", "N.O.V.A. Transformer Architecture. Uses RMSNorm, RoPE, causal self-attention, and SwiGLU layers with a 2048-token context window."),
    ("02_security.docx", "Account Security Policy. Multi-factor authentication and Argon2id password hashing protect user accounts from unauthorized access."),
    ("03_refunds.docx", "Customer Refund Policy. Eligible purchases may be refunded within thirty days of delivery with a valid receipt."),
    ("04_finance.docx", "Compound Interest Guide. Compound interest earns returns on both the initial principal and previously accumulated interest."),
    ("05_biology.docx", "Plant Photosynthesis. Chloroplasts convert sunlight, water, and carbon dioxide into glucose and oxygen."),
    ("06_physics.docx", "Classical Mechanics. Newton's second law states that net force equals mass multiplied by acceleration."),
    ("07_math.docx", "Calculus Fundamentals. A derivative measures the instantaneous rate of change of a function with respect to its variable."),
    ("08_history.docx", "Maritime History. The Suez Canal opened in 1869 and dramatically shortened shipping routes between Europe and Asia."),
    ("09_geography.docx", "World Geography. Mount Everest is the highest mountain above sea level, located in the Himalaya range."),
    ("10_legal.docx", "Intellectual Property. Patents grant inventors exclusive rights to novel inventions for a limited statutory period."),
    ("11_ops.docx", "Service Reliability. Liveness endpoints verify the process is running, while readiness endpoints confirm dependencies are available."),
    ("12_hr.docx", "Remote Work Guidelines. Employees may work remotely up to three days per week with manager approval and core hours overlap."),
]

QUERIES = [
    ("What normalization layer does the N.O.V.A. model use?", "01_transformer.docx"),
    ("How do we stop unauthorized people from entering accounts?", "02_security.docx"),
    ("How many days do customers have to return a purchase?", "03_refunds.docx"),
    ("How does earning interest on past interest work?", "04_finance.docx"),
    ("How do green plants make sugar from light?", "05_biology.docx"),
    ("Relationship between force, mass, and acceleration", "06_physics.docx"),
    ("Instantaneous slope of a mathematical function", "07_math.docx"),
    ("Which canal shortened ship travel between Europe and Asia?", "08_history.docx"),
    ("Tallest mountain peak above sea level", "09_geography.docx"),
    ("Legal protection for new inventions", "10_legal.docx"),
    ("Difference between liveness and readiness probes", "11_ops.docx"),
    ("How many days per week can staff work from home?", "12_hr.docx"),
    ("What context length does the decoder support?", "01_transformer.docx"),
    ("Which password hashing algorithm is recommended?", "02_security.docx"),
    ("Is a receipt required for getting money back?", "03_refunds.docx"),
    ("What do chloroplasts produce besides glucose?", "05_biology.docx"),
    # 8 unanswerable queries
    ("Best recipe for homemade pizza dough", None),
    ("How to tune a guitar by ear", None),
    ("What is the capital of Mars?", None),
    ("Tips for knitting a winter sweater", None),
    ("Rules of offside in soccer", None),
    ("How to replace a bicycle chain", None),
    ("Best brush for watercolor painting", None),
    ("How to potty train a golden retriever", None),
]


def _make_docx(text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(
            "word/document.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f"<w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>",
        )
    return buf.getvalue()


def _eval(runs: list[tuple[str | None, list[dict]]], k: int = 3) -> dict:
    ans = [(exp, r) for exp, r in runs if exp is not None]
    unans = [r for exp, r in runs if exp is None]
    hits = 0
    rr = 0.0
    for exp, res in ans:
        names = [x["filename"] for x in res[:k]]
        if exp in names:
            hits += 1
            rr += 1.0 / (names.index(exp) + 1)
    no_res = sum(1 for r in unans if len(r) == 0)
    return {
        f"hit_rate@{k}": round(hits / len(ans), 4),
        f"mrr@{k}": round(rr / len(ans), 4),
        "unanswerable_no_result_accuracy": round(no_res / len(unans), 4),
        "unanswerable_fpr": round(1.0 - no_res / len(unans), 4),
    }


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="nova_eval08e_"))
    eng = create_engine("sqlite:///" + (tmp / "eval08e.db").as_posix(), connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    db = sessionmaker(bind=eng)()

    u = User(full_name="Eval08E", email="eval08e@nova.dev", password_hash="x")
    db.add(u)
    db.flush()
    uid = u.id

    t0 = time.monotonic()
    emb = get_embedder()
    emb.embed_texts(["warmup"])
    warm_load_s = round(time.monotonic() - t0, 3)

    manifest = []
    t_pipe0 = time.monotonic()
    for fname, body in DOCS:
        data = _make_docx(body)
        assert validate_signature(".docx", data)
        pages, pcount = extract_pages(".docx", data)
        chunks = chunk_pages(pages)
        doc = Document(user_id=uid, object_key=f"{uid}/{fname}", filename=fname, detected_format="docx", size_bytes=len(data), page_count=pcount, status="ready")
        db.add(doc)
        db.flush()
        rows = [DocumentChunk(document_id=doc.id, chunk_index=i + 1, page_number=pn, text=ct) for i, (pn, ct) in enumerate(chunks)]
        db.add_all(rows)
        db.flush()
        index_document_embeddings(db, doc, rows, emb)
        manifest.append({"filename": fname, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "chunks": len(rows)})
    db.commit()
    pipeline_s = round(time.monotonic() - t_pipe0, 3)

    q_vecs = [emb.embed_texts([q])[0] for q, _ in QUERIES]
    kw_runs = [(exp, retrieve_chunks(db, uid, None, "library", q, top_k=5)) for q, exp in QUERIES]
    sem_results = {}
    for th in (0.25, 0.30, 0.35):
        runs = [
            (exp, retrieve_semantic_chunks(db, uid, None, "library", qv, top_k=5, min_score=th, expected_model_name=emb.model_name))
            for (_, exp), qv in zip(QUERIES, q_vecs)
        ]
        sem_results[f"{th:.2f}"] = _eval(runs, k=3)

    # Verify context assembly & citation preservation
    sample_hits = retrieve_semantic_chunks(db, uid, None, "library", q_vecs[0], top_k=3, min_score=0.25, expected_model_name=emb.model_name)
    ctx, sources = assemble_rag_context(sample_hits, max_chars=2400)
    assert "<retrieved_document" in ctx and sources[0]["filename"] == "01_transformer.docx"

    report = {
        "evaluation_id": "rag_eval_08e",
        "documents_count": len(DOCS),
        "queries_total": len(QUERIES),
        "model": emb.model_name,
        "dimension": 384,
        "timing": {"warm_load_s": warm_load_s, "extract_chunk_index_12_docx_s": pipeline_s},
        "keyword_k3": _eval(kw_runs, k=3),
        "semantic_k3": sem_results,
        "context_assembly_verified": True,
        "manifest": manifest,
    }
    out_dir = Path("evaluations/rag_eval_08e")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    db.close()
    print(json.dumps({"timing": report["timing"], "keyword_k3": report["keyword_k3"], "semantic_k3": sem_results}, indent=2))


if __name__ == "__main__":
    main()
