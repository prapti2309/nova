"""Combined PDF + DOCX cross-format RAG evaluation (08E.2).

Indexes all 12 DOCX (08E) + 12 PDF (08E.1) documents into a single isolated
SQLite library, verifies cross-format retrieval, manual vs library scope,
and exact citation preservation (PDF page_number preserved, DOCX page_number=None).
"""
import json
import tempfile
import time
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.models.schema import Conversation, ConversationDocument, Document, DocumentChunk, User
from app.services.document_service import (
    chunk_pages,
    extract_pages,
    index_document_embeddings,
    retrieve_semantic_chunks,
    validate_signature,
)
from app.services.embedding_service import get_embedder
from app.services.rag_service import assemble_rag_context
from scripts.eval_rag_08e import DOCS as DOCX_DOCS, _make_docx
from scripts.eval_rag_08e1 import PDF_DOCS, _make_text_pdf


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="nova_eval08e2_"))
    eng = create_engine("sqlite:///" + (tmp / "eval08e2.db").as_posix(), connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    db = sessionmaker(bind=eng)()

    u = User(full_name="Eval08E2", email="eval08e2@nova.dev", password_hash="x")
    db.add(u)
    db.flush()
    uid = u.id

    emb = get_embedder()
    t0 = time.monotonic()
    doc_ids = {}
    for fname, body in DOCX_DOCS:
        data = _make_docx(body)
        assert validate_signature(".docx", data)
        pages, pcount = extract_pages(".docx", data)
        chunks = chunk_pages(pages)
        doc = Document(user_id=uid, object_key=f"{uid}/{fname}", filename=fname, detected_format="docx", size_bytes=len(data), page_count=pcount, status="ready")
        db.add(doc); db.flush()
        rows = [DocumentChunk(document_id=doc.id, chunk_index=i + 1, page_number=pn, text=ct) for i, (pn, ct) in enumerate(chunks)]
        db.add_all(rows); db.flush()
        index_document_embeddings(db, doc, rows, emb)
        doc_ids[fname] = doc.id

    for fname, page_list in PDF_DOCS:
        data = _make_text_pdf(page_list)
        assert validate_signature(".pdf", data)
        pages, pcount = extract_pages(".pdf", data)
        chunks = chunk_pages(pages)
        doc = Document(user_id=uid, object_key=f"{uid}/{fname}", filename=fname, detected_format="pdf", size_bytes=len(data), page_count=pcount, status="ready")
        db.add(doc); db.flush()
        rows = [DocumentChunk(document_id=doc.id, chunk_index=i + 1, page_number=pn, text=ct) for i, (pn, ct) in enumerate(chunks)]
        db.add_all(rows); db.flush()
        index_document_embeddings(db, doc, rows, emb)
        doc_ids[fname] = doc.id

    db.commit()
    index_all_s = round(time.monotonic() - t0, 3)

    # Cross-format query: both 02_security.docx and p02_security.pdf must be retrieved
    qv_sec = emb.embed_texts(["How does multi-factor authentication protect user accounts?"])[0]
    hits_lib = retrieve_semantic_chunks(db, uid, None, "library", qv_sec, top_k=5, min_score=0.25, expected_model_name=emb.model_name)
    hit_names = {h["filename"] for h in hits_lib[:2]}
    assert "02_security.docx" in hit_names and "p02_security.pdf" in hit_names

    # Verify PDF preserves page_number=1 and DOCX keeps page_number=None (never fabricated)
    for h in hits_lib[:2]:
        if h["filename"].endswith(".pdf"):
            assert h["page_number"] == 1
        else:
            assert h["page_number"] is None

    ctx, sources = assemble_rag_context(hits_lib[:2], max_chars=2400)
    assert len(sources) == 2 and "02_security.docx" in ctx and "p02_security.pdf" in ctx

    # Verify manual scope restricts strictly to attached document
    conv = Conversation(user_id=uid, title="Manual Cross", document_scope="manual")
    db.add(conv); db.flush()
    db.add(ConversationDocument(conversation_id=conv.id, document_id=doc_ids["p02_security.pdf"]))
    db.commit()
    hits_manual = retrieve_semantic_chunks(db, uid, conv.id, "manual", qv_sec, top_k=5, min_score=0.25, expected_model_name=emb.model_name)
    assert len(hits_manual) == 1 and hits_manual[0]["filename"] == "p02_security.pdf"

    report = {
        "evaluation_id": "rag_eval_08e2",
        "documents_total": len(DOCX_DOCS) + len(PDF_DOCS),
        "docx_count": len(DOCX_DOCS),
        "pdf_count": len(PDF_DOCS),
        "model": emb.model_name,
        "dimension": 384,
        "index_24_docs_s": index_all_s,
        "cross_format_top2": [{"filename": h["filename"], "page_number": h["page_number"], "score": h["score"]} for h in hits_lib[:2]],
        "manual_scope_verified": True,
        "docx_page_not_fabricated": True,
        "pdf_page_preserved": True,
    }
    out_dir = Path("evaluations/rag_eval_08e2")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    db.close()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
