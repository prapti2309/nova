from app.services.rag_service import assemble_rag_context


def test_context_assembly_dedup_budget_and_delimiters():
    chunks = [
        {"document_id": "d1", "filename": "doc1.txt", "page_number": 2, "chunk_id": "c1", "chunk_index": 1, "score": 0.9, "excerpt": "Alpha fact"},
        {"document_id": "d1", "filename": "doc1.txt", "page_number": 2, "chunk_id": "c1", "chunk_index": 1, "score": 0.9, "excerpt": "Alpha fact"},  # dup
        {"document_id": "d2", "filename": "doc2.txt", "page_number": 1, "chunk_id": "c2", "chunk_index": 1, "score": 0.8, "excerpt": "B" * 500},  # exceeds small budget
    ]
    ctx, sources = assemble_rag_context(chunks, max_chars=200)
    assert len(sources) == 1
    assert sources[0]["filename"] == "doc1.txt"
    assert sources[0]["page_number"] == 2
    assert '<retrieved_document name="doc1.txt" page="2" chunk="1">' in ctx
    assert "Alpha fact" in ctx
    assert "</retrieved_document>" in ctx
    assert "doc2.txt" not in ctx


def test_empty_retrieval_returns_empty_context():
    ctx, sources = assemble_rag_context([])
    assert ctx == ""
    assert sources == []
