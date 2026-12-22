import os
import re
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_csrf
from app.core.config import get_settings
from app.core.database import SessionLocal, get_db
from app.models.schema import Conversation, ConversationDocument, Document, DocumentChunk, UsageRecord, User
from app.services.document_service import (
    MalwareScanError,
    chunk_pages,
    extract_pages,
    index_document_embeddings,
    retrieve_chunks,
    scan_bytes,
    validate_signature,
)
from app.services.embedding_service import EmbeddingUnavailableError, get_embedder

router = APIRouter(prefix="/api/v1", tags=["documents"])
ALLOWED_FORMATS = {".pdf": "pdf", ".txt": "txt", ".docx": "docx"}


class AttachDocReq(BaseModel):
    document_id: str


class SearchDocsReq(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    conversation_id: Optional[str] = None
    document_scope: str = Field(default="manual", pattern="^(manual|library)$")
    top_k: int = Field(default=5, ge=1, le=20)


def _safe_name(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]", "_", os.path.basename(name))[:180] or "document"


def _doc_dict(d: Document) -> dict:
    return {
        "id": d.id,
        "filename": d.filename,
        "detected_format": d.detected_format,
        "size_bytes": d.size_bytes,
        "page_count": d.page_count,
        "status": d.status,
        "created_at": d.created_at.isoformat(),
    }


def process_document_job(doc_id: str, ext: str, storage_path: str) -> None:
    db = SessionLocal()
    try:
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if not doc:
            return
        doc.status = "processing"
        db.commit()

        data = Path(storage_path).read_bytes()
        scan_bytes(data)
        pages, page_count = extract_pages(ext, data)
        chunks = chunk_pages(pages)

        # Idempotent: clear any prior chunks before inserting
        db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete()
        chunk_rows: list[DocumentChunk] = []
        for idx, (page_no, ch) in enumerate(chunks, start=1):
            row = DocumentChunk(
                document_id=doc.id,
                chunk_index=idx,
                page_number=page_no,
                text=ch,
                chunking_version="v1",
                embedding_version="keyword-v1",
            )
            db.add(row)
            chunk_rows.append(row)
        db.flush()

        if get_settings().semantic_indexing_enabled:
            embedder = get_embedder()
            index_document_embeddings(db, doc, chunk_rows, embedder)
            for row in chunk_rows:
                row.embedding_version = embedder.model_name

        doc.page_count = page_count
        doc.status = "ready"
        db.commit()
    except (MalwareScanError, EmbeddingUnavailableError, ValueError, Exception):
        db.rollback()
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if doc:
            doc.status = "failed"
            db.commit()
    finally:
        db.close()


@router.get("/documents")
def list_documents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    docs = db.query(Document).filter(Document.user_id == user.id).order_by(Document.created_at.desc()).all()
    return {"documents": [_doc_dict(d) for d in docs]}


@router.post("/documents", status_code=201)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    pair=Depends(verify_csrf),
    db: Session = Depends(get_db),
):
    user = pair[0]
    settings = get_settings()
    safe = _safe_name(file.filename or "file.txt")
    ext = Path(safe).suffix.lower()
    if ext not in ALLOWED_FORMATS:
        raise HTTPException(status_code=400, detail="Unsupported format. Allowed: PDF, TXT, DOCX.")

    data = await file.read()
    if len(data) > settings.max_file_bytes:
        raise HTTPException(status_code=413, detail="File exceeds 15 MB limit.")
    if not validate_signature(ext, data):
        raise HTTPException(status_code=400, detail="Invalid or corrupted file signature.")

    user_dir = Path(settings.upload_dir) / user.id
    user_dir.mkdir(parents=True, exist_ok=True)
    obj_key = f"{user.id}/{safe}"
    dest = user_dir / safe
    dest.write_bytes(data)

    doc = Document(
        user_id=user.id,
        object_key=obj_key,
        filename=safe,
        detected_format=ALLOWED_FORMATS[ext],
        size_bytes=len(data),
        status="uploaded",
    )
    db.add(doc)
    usage = db.query(UsageRecord).filter(UsageRecord.user_id == user.id).first()
    if usage:
        usage.documents_count += 1
    db.commit()
    db.refresh(doc)

    background_tasks.add_task(process_document_job, doc.id, ext, str(dest))
    return {"document": _doc_dict(doc)}


@router.post("/documents/{document_id}/retry")
def retry_document(
    document_id: str,
    background_tasks: BackgroundTasks,
    pair=Depends(verify_csrf),
    db: Session = Depends(get_db),
):
    user = pair[0]
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    dest = Path(get_settings().upload_dir) / doc.object_key
    if not dest.exists():
        raise HTTPException(status_code=404, detail="Stored file not found.")
    doc.status = "uploaded"
    db.commit()
    background_tasks.add_task(process_document_job, doc.id, f".{doc.detected_format}", str(dest))
    return {"document": _doc_dict(doc)}


@router.post("/documents/search")
def search_documents(payload: SearchDocsReq, pair=Depends(verify_csrf), db: Session = Depends(get_db)):
    user = pair[0]
    if payload.conversation_id:
        conv = db.query(Conversation).filter(Conversation.id == payload.conversation_id, Conversation.user_id == user.id).first()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found.")
    results = retrieve_chunks(db, user.id, payload.conversation_id, payload.document_scope, payload.query, payload.top_k)
    return {"results": results}


@router.get("/documents/{document_id}")
def get_document(document_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"document": _doc_dict(doc)}


@router.delete("/documents/{document_id}")
def delete_document(document_id: str, pair=Depends(verify_csrf), db: Session = Depends(get_db)):
    user = pair[0]
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    p = Path(get_settings().upload_dir) / doc.object_key
    if p.exists():
        p.unlink()
    db.delete(doc)
    db.commit()
    return {"ok": True}


@router.post("/conversations/{conversation_id}/documents", status_code=201)
def attach_document(conversation_id: str, payload: AttachDocReq, pair=Depends(verify_csrf), db: Session = Depends(get_db)):
    user = pair[0]
    conv = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.user_id == user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    doc = db.query(Document).filter(Document.id == payload.document_id, Document.user_id == user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    count = db.query(ConversationDocument).filter(ConversationDocument.conversation_id == conv.id).count()
    if count >= get_settings().max_docs_per_conversation:
        raise HTTPException(status_code=400, detail="Maximum 10 documents per conversation.")
    exists = db.query(ConversationDocument).filter(ConversationDocument.conversation_id == conv.id, ConversationDocument.document_id == doc.id).first()
    if not exists:
        db.add(ConversationDocument(conversation_id=conv.id, document_id=doc.id))
        db.commit()
    return {"ok": True}


@router.delete("/conversations/{conversation_id}/documents/{document_id}")
def detach_document(conversation_id: str, document_id: str, pair=Depends(verify_csrf), db: Session = Depends(get_db)):
    user = pair[0]
    conv = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.user_id == user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    db.query(ConversationDocument).filter(ConversationDocument.conversation_id == conv.id, ConversationDocument.document_id == document_id).delete()
    db.commit()
    return {"ok": True}
