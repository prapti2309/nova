"""RAG orchestration and prompt-injection-aware context assembly.

Retrieved document text is treated strictly as untrusted data and returned
separately from system instructions along with structured source metadata.
"""
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.services.document_service import retrieve_chunks, retrieve_semantic_chunks
from app.services.embedding_service import EmbeddingUnavailableError, get_embedder


def assemble_rag_context(chunks: list[dict], max_chars: int = 2400) -> tuple[str, list[dict]]:
    """Deduplicate, budget-bound, and delimit retrieved chunks.

    Returns (delimited_context_text, structured_sources).
    """
    if not chunks:
        return "", []

    seen: set[tuple[str, int]] = set()
    parts: list[str] = []
    sources: list[dict] = []
    used = 0

    for ch in chunks:
        key = (ch["document_id"], ch["chunk_index"])
        if key in seen:
            continue
        seen.add(key)

        excerpt = (ch.get("excerpt") or "").strip()
        if not excerpt:
            continue

        page_attr = f' page="{ch["page_number"]}"' if ch.get("page_number") is not None else ""
        block = (
            f'<retrieved_document name="{ch["filename"]}"{page_attr} chunk="{ch["chunk_index"]}">\n'
            f"{excerpt}\n"
            f"</retrieved_document>"
        )
        if used + len(block) > max_chars:
            break
        parts.append(block)
        used += len(block) + 1
        sources.append(
            {
                "document_id": ch["document_id"],
                "filename": ch["filename"],
                "page_number": ch.get("page_number"),
                "chunk_id": ch.get("chunk_id"),
                "chunk_index": ch["chunk_index"],
                "score": ch.get("score"),
            }
        )

    return "\n".join(parts), sources


def retrieve_context_for_chat(
    db: Session,
    user_id: str,
    conversation_id: str,
    document_scope: str,
    query: str,
    max_chars: int = 2400,
) -> tuple[str, list[dict], str]:
    """Return (delimited_context, sources, strategy_used).

    strategy_used is 'semantic', 'keyword', or 'unavailable'.
    Never fabricates retrieved context or embeddings.
    """
    s = get_settings()
    if s.semantic_indexing_enabled:
        try:
            embedder = get_embedder()
            qvec = embedder.embed_texts([query])[0]
            chunks = retrieve_semantic_chunks(
                db,
                user_id,
                conversation_id,
                document_scope,
                qvec,
                top_k=s.retrieval_top_k,
                min_score=s.retrieval_min_score,
                expected_model_name=embedder.model_name,
            )
            ctx, sources = assemble_rag_context(chunks, max_chars=max_chars)
            return ctx, sources, "semantic"
        except (EmbeddingUnavailableError, ValueError):
            return "", [], "unavailable"

    chunks = retrieve_chunks(db, user_id, conversation_id, document_scope, query, top_k=s.retrieval_top_k)
    ctx, sources = assemble_rag_context(chunks, max_chars=max_chars)
    return ctx, sources, "keyword"
