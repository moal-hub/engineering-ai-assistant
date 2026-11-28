"""Stores embeddings in SQLite and finds the most similar ones (brute-force search)."""
import numpy as np

from app import config
from app.database import db_connection


def insert_embeddings(connection, chunks: list[dict], vectors: np.ndarray) -> None:
    """Save one vector per chunk. Uses the caller's connection so it joins its transaction."""
    rows = [
        (chunk["chunk_id"], config.EMBEDDING_MODEL_NAME, vector.astype(np.float32).tobytes())
        for chunk, vector in zip(chunks, vectors)
    ]
    connection.executemany(
        "INSERT INTO chunk_embeddings (chunk_id, model_name, embedding) VALUES (?, ?, ?)",
        rows,
    )


def load_all_embeddings() -> tuple[list[dict], np.ndarray]:
    """Return (chunks, matrix). Row i of the matrix is the vector of chunks[i]."""
    with db_connection() as connection:
        rows = connection.execute(
            """
            SELECT c.*, e.embedding
            FROM chunks c
            JOIN chunk_embeddings e ON e.chunk_id = c.chunk_id
            WHERE e.model_name = ?
            ORDER BY c.document_id, c.chunk_index
            """,
            (config.EMBEDDING_MODEL_NAME,),
        ).fetchall()

    if not rows:
        return [], np.empty((0, 0), dtype=np.float32)

    chunks = []
    vectors = []
    for row in rows:
        chunk = dict(row)
        vectors.append(np.frombuffer(chunk.pop("embedding"), dtype=np.float32))
        chunks.append(chunk)
    return chunks, np.vstack(vectors)


def rank_by_similarity(query_vector: np.ndarray, matrix: np.ndarray, top_k: int) -> list[tuple[int, float]]:
    """
    Compare the question vector with every chunk vector.
    Because all vectors have length 1, the dot product IS the cosine similarity.
    Returns [(row_index, score), ...] with the best match first.
    """
    scores = matrix @ query_vector
    top_k = min(top_k, len(scores))
    best_first = np.argsort(scores)[::-1][:top_k]
    return [(int(index), float(scores[index])) for index in best_first]
