"""
Uses the REAL embedding model to prove that search understands meaning,
not just shared words. The first run downloads the model (about 70 MB).
"""
import numpy as np
import pytest

from app.exceptions import EmbeddingError
from app.services import embedding_service


def test_related_text_scores_higher_than_unrelated_text():
    question = "What voltage does the device need?"
    related = "The module operates from a 3.0 V to 3.6 V power supply."  # no word "voltage"!
    unrelated = "The package dimensions are 18 mm by 25 mm."

    try:
        vectors = embedding_service.embed_texts([question, related, unrelated])
    except EmbeddingError:
        pytest.skip("Real embedding model not available (not installed or not downloaded).")

    question_vector, related_vector, unrelated_vector = vectors
    assert np.isclose(np.linalg.norm(question_vector), 1.0, atol=1e-3)
    assert question_vector @ related_vector > question_vector @ unrelated_vector
