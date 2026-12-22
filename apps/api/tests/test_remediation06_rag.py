import io
import zipfile
from fastapi.testclient import TestClient

from app.main import app


def _make_minimal_docx(text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(
            "word/document.xml",
            f'<?xml version="1.0" encoding="UTF-8"?>'
            f'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f"<w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>",
        )
    return buf.getvalue()


def test_document_validation_processing_and_scoped_retrieval():
    with TestClient(app) as client:
        ra = client.post("/api/v1/auth/register", json={"full_name": "Rag User A", "email": "raga@nova.dev", "password": "Password123!"})
        assert ra.status_code == 201
        csrf_a = {"X-CSRF-Token": ra.json()["csrf_token"]}

        # Spoofed PDF signature rejected
        bad = client.post(
            "/api/v1/documents",
            files={"file": ("fake.pdf", b"not a real pdf", "application/pdf")},
            headers=csrf_a,
        )
        assert bad.status_code == 400

        # Valid TXT upload -> processed to ready
        up_txt = client.post(
            "/api/v1/documents",
            files={"file": ("notes.txt", b"Scaled dot product attention divides by sqrt dk", "text/plain")},
            headers=csrf_a,
        )
        assert up_txt.status_code == 201
        doc_txt_id = up_txt.json()["document"]["id"]
        assert client.get(f"/api/v1/documents/{doc_txt_id}").json()["document"]["status"] == "ready"

        # Valid DOCX upload -> processed to ready
        up_docx = client.post(
            "/api/v1/documents",
            files={"file": ("guide.docx", _make_minimal_docx("Transformer RMSNorm and RoPE architecture"), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            headers=csrf_a,
        )
        assert up_docx.status_code == 201
        doc_docx_id = up_docx.json()["document"]["id"]
        assert client.get(f"/api/v1/documents/{doc_docx_id}").json()["document"]["status"] == "ready"

        # Create conversation & test manual scope before attachment => empty
        cid = client.post("/api/v1/conversations", json={"title": "RAG Test"}, headers=csrf_a).json()["conversation"]["id"]
        s_empty = client.post("/api/v1/documents/search", json={"query": "attention", "conversation_id": cid, "document_scope": "manual"}, headers=csrf_a)
        assert s_empty.status_code == 200
        assert len(s_empty.json()["results"]) == 0

        # Attach TXT and search manual scope => finds notes.txt
        assert client.post(f"/api/v1/conversations/{cid}/documents", json={"document_id": doc_txt_id}, headers=csrf_a).status_code == 201
        s_manual = client.post("/api/v1/documents/search", json={"query": "attention", "conversation_id": cid, "document_scope": "manual"}, headers=csrf_a)
        assert len(s_manual.json()["results"]) == 1
        assert s_manual.json()["results"][0]["filename"] == "notes.txt"

        # Library scope => finds guide.docx too
        s_lib = client.post("/api/v1/documents/search", json={"query": "RMSNorm", "conversation_id": cid, "document_scope": "library"}, headers=csrf_a)
        assert len(s_lib.json()["results"]) == 1
        assert s_lib.json()["results"][0]["filename"] == "guide.docx"

        # Cross-user isolation: User B cannot retrieve User A's chunks
        client2 = TestClient(app)
        rb = client2.post("/api/v1/auth/register", json={"full_name": "Rag User B", "email": "ragb@nova.dev", "password": "Password123!"})
        csrf_b = {"X-CSRF-Token": rb.json()["csrf_token"]}
        s_b = client2.post("/api/v1/documents/search", json={"query": "attention", "document_scope": "library"}, headers=csrf_b)
        assert s_b.status_code == 200
        assert len(s_b.json()["results"]) == 0
