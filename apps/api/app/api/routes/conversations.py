import json
from typing import Optional
import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_csrf
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import rate_limiter
from app.models.schema import Conversation, Message, UsageRecord, User, utcnow
from app.services.rag_service import retrieve_context_for_chat

router = APIRouter(prefix="/api/v1", tags=["conversations"])


class CreateConvReq(BaseModel):
    title: str = Field(default="New conversation", max_length=255)
    document_scope: str = Field(default="manual", pattern="^(manual|library)$")


class UpdateConvReq(BaseModel):
    title: Optional[str] = Field(default=None, max_length=255)
    document_scope: Optional[str] = Field(default=None, pattern="^(manual|library)$")


class ChatCompletionReq(BaseModel):
    conversation_id: str
    message: str = Field(min_length=1, max_length=16000)
    parent_message_id: Optional[str] = None


def _conv_dict(c: Conversation) -> dict:
    return {
        "id": c.id,
        "title": c.title,
        "document_scope": c.document_scope,
        "created_at": c.created_at.isoformat(),
        "updated_at": c.updated_at.isoformat(),
    }


def _msg_dict(m: Message) -> dict:
    return {
        "id": m.id,
        "conversation_id": m.conversation_id,
        "role": m.role,
        "content": m.content,
        "seq": m.seq,
        "parent_message_id": m.parent_message_id,
        "revision": m.revision,
        "citations": json.loads(m.citations_json or "[]"),
        "created_at": m.created_at.isoformat(),
    }


@router.get("/conversations")
def list_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = db.query(Conversation).filter(Conversation.user_id == user.id).order_by(Conversation.updated_at.desc()).all()
    return {"conversations": [_conv_dict(c) for c in items]}


@router.post("/conversations", status_code=201)
def create_conversation(payload: CreateConvReq, pair=Depends(verify_csrf), db: Session = Depends(get_db)):
    user = pair[0]
    conv = Conversation(user_id=user.id, title=payload.title.strip() or "New conversation", document_scope=payload.document_scope)
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return {"conversation": _conv_dict(conv)}


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.user_id == user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"conversation": _conv_dict(conv), "messages": [_msg_dict(m) for m in conv.messages]}


@router.patch("/conversations/{conversation_id}")
def update_conversation(conversation_id: str, payload: UpdateConvReq, pair=Depends(verify_csrf), db: Session = Depends(get_db)):
    user = pair[0]
    conv = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.user_id == user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    if payload.title is not None:
        conv.title = payload.title.strip() or conv.title
    if payload.document_scope is not None:
        conv.document_scope = payload.document_scope
    conv.updated_at = utcnow()
    db.commit()
    return {"conversation": _conv_dict(conv)}


@router.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str, pair=Depends(verify_csrf), db: Session = Depends(get_db)):
    user = pair[0]
    conv = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.user_id == user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    db.delete(conv)
    db.commit()
    return {"ok": True}


@router.get("/conversations/{conversation_id}/messages")
def list_messages(conversation_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.user_id == user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"messages": [_msg_dict(m) for m in conv.messages]}


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.post("/chat/completions")
def chat_completions(payload: ChatCompletionReq, pair=Depends(verify_csrf), db: Session = Depends(get_db)):
    user = pair[0]
    s = get_settings()
    rate_limiter.check(f"chat:user:{user.id}", s.rate_limit_chat_max, s.rate_limit_chat_window_seconds)
    conv = db.query(Conversation).filter(Conversation.id == payload.conversation_id, Conversation.user_id == user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    next_seq = (conv.messages[-1].seq + 1) if conv.messages else 1
    user_msg = Message(
        conversation_id=conv.id,
        role="user",
        content=payload.message,
        seq=next_seq,
        parent_message_id=payload.parent_message_id,
    )
    db.add(user_msg)
    if conv.title == "New conversation":
        conv.title = payload.message[:60]
    conv.updated_at = utcnow()
    usage = db.query(UsageRecord).filter(UsageRecord.user_id == user.id).first()
    if usage:
        usage.requests_count += 1
    db.commit()
    db.refresh(user_msg)

    settings = get_settings()
    rag_context, rag_sources, rag_strategy = retrieve_context_for_chat(
        db, user.id, conv.id, conv.document_scope, payload.message
    )
    req_messages = [{"role": m.role, "content": m.content} for m in conv.messages]
    gen_payload = {"messages": req_messages}
    if rag_context:
        gen_payload["context"] = rag_context

    def stream():
        yield _sse("start", {"conversation_id": conv.id, "user_message": _msg_dict(user_msg), "rag_strategy": rag_strategy})
        if not settings.inference_service_url:
            yield _sse("error", {
                "code": "inference_unavailable",
                "message": "The N.O.V.A. PyTorch inference service is not connected. Configure NOVA_INFERENCE_SERVICE_URL to enable live generation.",
            })
            return

        try:
            with httpx.Client(trust_env=False, timeout=60.0) as inf_client, inf_client.stream(
                "POST",
                f"{settings.inference_service_url.rstrip('/')}/generate",
                json=gen_payload,
            ) as resp:
                if resp.status_code != 200:
                    yield _sse("error", {"code": "inference_error", "message": "Inference service returned an error."})
                    return
                parts = []
                for chunk in resp.iter_text():
                    if chunk:
                        parts.append(chunk)
                        yield _sse("content", {"delta": chunk})
                full = "".join(parts)
                assistant_msg = Message(
                    conversation_id=conv.id,
                    role="assistant",
                    content=full,
                    seq=next_seq + 1,
                    citations_json=json.dumps(rag_sources),
                )
                db.add(assistant_msg)
                db.commit()
                db.refresh(assistant_msg)
                yield _sse("complete", {"message": _msg_dict(assistant_msg), "sources": rag_sources, "rag_strategy": rag_strategy})
        except httpx.HTTPError:
            yield _sse("error", {"code": "inference_unreachable", "message": "Could not reach the N.O.V.A. inference service."})

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"})
