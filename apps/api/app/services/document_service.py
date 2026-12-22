import io
import logging
import zipfile
import xml.etree.ElementTree as ET
from pypdf import PdfReader
from pypdf.errors import PdfReadError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.schema import ConversationDocument, Document, DocumentChunk

logger = logging.getLogger("nova.documents")


class MalwareScanError(Exception):
    def __init__(self, message: str, status_code: str = "scan_failed"):
        super().__init__(message)
        self.status_code = status_code


def scan_bytes(data: bytes) -> str:
    """Configurable malware scanning adapter.

    Returns 'clean' (when scanner passes), 'skipped' (when disabled in dev),
    or raises MalwareScanError('infected' | 'scanner_unavailable').
    """
    if not get_settings().malware_scan_enabled:
        logger.info("[DEV] Malware scan skipped (NOVA_MALWARE_SCAN_ENABLED=false).")
        return "skipped"
    # Production ClamAV integration point: fail closed when enabled without scanner daemon.
    raise MalwareScanError("Mandatory malware scanner is unavailable.", status_code="scanner_unavailable")


def validate_signature(ext: str, data: bytes) -> bool:
    if not data:
        return False
    if ext == ".pdf":
        return data.startswith(b"%PDF-")
    if ext == ".docx":
        if not data.startswith(b"PK\x03\x04"):
            return False
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                return "word/document.xml" in zf.namelist()
        except zipfile.BadZipFile:
            return False
    if ext == ".txt":
        return b"\x00" not in data[:4096]
    return False


def extract_pages(ext: str, data: bytes) -> tuple[list[tuple[int | None, str]], int | None]:
    """Return list of (page_number, text) segments and total page count."""
    settings = get_settings()
    if ext == ".txt":
        text = data.decode("utf-8", errors="replace").strip()
        if not text:
            raise ValueError("TXT document is empty.")
        return [(None, text)], None

    if ext == ".docx":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                xml_bytes = zf.read("word/document.xml")
            root = ET.fromstring(xml_bytes)
            texts = [el.text for el in root.iter() if el.tag.endswith("}t") and el.text]
            joined = " ".join(texts).strip()
            if not joined:
                raise ValueError("DOCX document contains no extractable text.")
            return [(None, joined)], None
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError("Failed to extract text from DOCX archive.") from exc

    if ext == ".pdf":
        try:
            reader = PdfReader(io.BytesIO(data))
        except (PdfReadError, Exception) as exc:
            raise ValueError("PDF file is corrupted or malformed.") from exc

        if reader.is_encrypted:
            raise ValueError("Encrypted PDFs are not supported.")

        num_pages = len(reader.pages)
        if num_pages > settings.max_pdf_pages:
            raise ValueError(f"PDF exceeds the {settings.max_pdf_pages}-page limit ({num_pages} pages).")

        pages: list[tuple[int | None, str]] = []
        for idx, page in enumerate(reader.pages, start=1):
            t = (page.extract_text() or "").strip()
            if t:
                pages.append((idx, t))

        if not pages:
            raise ValueError("PDF contains no extractable text (possibly image-only; OCR not configured).")
        return pages, num_pages

    raise ValueError(f"Unsupported format: {ext}")


def chunk_pages(pages: list[tuple[int | None, str]], chunk_size: int = 400, overlap: int = 50) -> list[tuple[int | None, str]]:
    out: list[tuple[int | None, str]] = []
    step = max(1, chunk_size - overlap)
    for page_no, text in pages:
        words = text.split()
        for i in range(0, len(words), step):
            out.append((page_no, " ".join(words[i : i + chunk_size])))
    return out


def retrieve_chunks(
    db: Session,
    user_id: str,
    conversation_id: str | None,
    document_scope: str,
    query: str,
    top_k: int = 5,
) -> list[dict]:
    """Baseline keyword retrieval strictly scoped to user + ready documents."""
    keywords = {w.lower().strip(".,?!") for w in query.split() if len(w) > 2}
    q = db.query(DocumentChunk).join(Document, DocumentChunk.document_id == Document.id).filter(
        Document.user_id == user_id,
        Document.status == "ready",
    )
    if document_scope == "manual":
        if not conversation_id:
            return []
        attached_ids = [
            row.document_id
            for row in db.query(ConversationDocument).filter(ConversationDocument.conversation_id == conversation_id).all()
        ]
        if not attached_ids:
            return []
        q = q.filter(Document.id.in_(attached_ids))

    scored = []
    for ch in q.all():
        text_l = ch.text.lower()
        hits = sum(1 for k in keywords if k in text_l) if keywords else 1
        if hits > 0:
            scored.append((hits, ch))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        {
            "document_id": ch.document_id,
            "filename": ch.document.filename if ch.document else "Document",
            "page_number": ch.page_number,
            "chunk_index": ch.chunk_index,
            "score": hits,
            "excerpt": ch.text[:240],
        }
        for hits, ch in scored[:top_k]
    ]


def index_document_embeddings(db: Session, doc: Document, chunk_rows: list[DocumentChunk], embedder) -> int:
    """Generate and persist embeddings atomically for a document's chunks.

    Generates vectors BEFORE deleting any existing index so a failed embedder
    call does not destroy a previously valid index.
    """
    from app.models.schema import ChunkEmbedding
    from app.services.embedding_service import normalize_vector, pack_vector

    if not chunk_rows:
        return 0
    texts = [c.text for c in chunk_rows]
    vectors = embedder.embed_texts(texts)
    if len(vectors) != len(chunk_rows):
        raise ValueError("Embedder returned mismatched vector count.")

    dims = {len(v) for v in vectors}
    if len(dims) != 1:
        raise ValueError("Embedder returned inconsistent vector dimensions.")
    dim = next(iter(dims))

    normed = [normalize_vector(v) for v in vectors]
    db.query(ChunkEmbedding).filter(ChunkEmbedding.document_id == doc.id).delete()
    for ch, vec in zip(chunk_rows, normed):
        db.add(
            ChunkEmbedding(
                document_chunk_id=ch.id,
                document_id=doc.id,
                model_name=embedder.model_name,
                dimension=dim,
                vector_blob=pack_vector(vec),
            )
        )
    db.flush()
    return len(normed)


def retrieve_semantic_chunks(
    db: Session,
    user_id: str,
    conversation_id: str | None,
    document_scope: str,
    query_vector: list[float],
    top_k: int = 5,
    min_score: float = 0.25,
    expected_model_name: str | None = None,
) -> list[dict]:
    """Semantic cosine-similarity retrieval strictly scoped to user + ready documents."""
    from app.models.schema import ChunkEmbedding
    from app.services.embedding_service import cosine_similarity, unpack_vector

    q = (
        db.query(ChunkEmbedding, DocumentChunk, Document)
        .join(DocumentChunk, ChunkEmbedding.document_chunk_id == DocumentChunk.id)
        .join(Document, DocumentChunk.document_id == Document.id)
        .filter(Document.user_id == user_id, Document.status == "ready")
    )
    if document_scope == "manual":
        if not conversation_id:
            return []
        attached_ids = [
            row.document_id
            for row in db.query(ConversationDocument).filter(ConversationDocument.conversation_id == conversation_id).all()
        ]
        if not attached_ids:
            return []
        q = q.filter(Document.id.in_(attached_ids))

    scored = []
    for emb, ch, doc in q.all():
        if expected_model_name and emb.model_name != expected_model_name:
            raise ValueError(f"Embedding model mismatch: index='{emb.model_name}', query='{expected_model_name}'")
        vec = unpack_vector(emb.vector_blob, emb.dimension)
        score = cosine_similarity(query_vector, vec)
        if score >= min_score:
            scored.append((score, ch, doc))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        {
            "document_id": doc.id,
            "chunk_id": ch.id,
            "filename": doc.filename,
            "page_number": ch.page_number,
            "chunk_index": ch.chunk_index,
            "score": round(score, 4),
            "excerpt": ch.text[:240],
        }
        for score, ch, doc in scored[:top_k]
    ]
