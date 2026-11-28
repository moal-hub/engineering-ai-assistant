from app.services import embedding_service, vector_store


def search_chunks(question: str, top_k: int, document_ids: list[str] | None = None) -> list[dict]:
    """Find the chunks whose meaning is closest to the question."""
    chunks, matrix = vector_store.load_all_embeddings()
    if document_ids:  # only search the documents the user ticked
        keep = [i for i, c in enumerate(chunks) if c["document_id"] in document_ids]
        chunks = [chunks[i] for i in keep]
        matrix = matrix[keep] if keep else matrix[:0]
    if not chunks:
        return []  # nothing to search, so no need to load the model

    query_vector = embedding_service.embed_query(question)
    ranked = vector_store.rank_by_similarity(query_vector, matrix, top_k)

    results = []
    for index, score in ranked:
        chunk = chunks[index]
        results.append(
            {
                "chunk_id": chunk["chunk_id"],
                "document_id": chunk["document_id"],
                "filename": chunk["filename"],
                "page_number": chunk["page_number"],
                "text": chunk["text"],
                "score": round(score, 4),
            }
        )
    return results
