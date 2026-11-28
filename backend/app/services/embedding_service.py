"""Turns text into embedding vectors using a small model that runs locally."""
import logging
from functools import lru_cache

import numpy as np

from app import config
from app.exceptions import EmbeddingError

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _load_model():
    """Load the model once and reuse it (loading takes a few seconds)."""
    # Imported here so the server starts fast and tests that use a fake
    # embedder don't need this library.
    from fastembed import TextEmbedding

    return TextEmbedding(
        model_name=config.EMBEDDING_MODEL_NAME,
        cache_dir=str(config.MODEL_CACHE_DIR),
    )


def embed_texts(texts: list[str]) -> np.ndarray:
    """Return a 2D array: one normalized vector (row) per input text."""
    if not texts:
        return np.empty((0, 0), dtype=np.float32)
    try:
        model = _load_model()
        vectors = np.array(list(model.embed(texts)), dtype=np.float32)
    except Exception as error:
        logger.warning("Embedding failed: %s", type(error).__name__)
        raise EmbeddingError(
            "Could not generate embeddings. Check that the embedding model is installed "
            "and can be downloaded."
        ) from error
    return normalize(vectors)


def embed_query(question: str) -> np.ndarray:
    """Return the vector for a single question."""
    return embed_texts([question])[0]


def normalize(vectors: np.ndarray) -> np.ndarray:
    """Scale each vector to length 1, so a dot product equals cosine similarity."""
    lengths = np.linalg.norm(vectors, axis=1, keepdims=True)
    lengths[lengths == 0] = 1  # avoid dividing by zero
    return vectors / lengths
