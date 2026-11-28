import re
import zlib
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import config
from app.database import init_db
from app.main import app
from app.services import document_service, embedding_service, generation_service

SAMPLE_DIR = Path(__file__).resolve().parent.parent.parent / "sample_documents"
FAKE_DIMENSIONS = 256


def fake_embed_texts(texts):
    """
    A fast stand-in for the real model: each word increments one slot of a
    vector, so texts sharing words get similar vectors. It lets us test our
    own code (storage, ranking, API) without downloading the real model.
    It does NOT understand meaning - see test_real_embedding_model.py for that.
    """
    vectors = np.zeros((len(texts), FAKE_DIMENSIONS), dtype=np.float32)
    for row, text in enumerate(texts):
        for word in re.findall(r"[a-z0-9.]+", text.lower()):
            vectors[row, zlib.crc32(word.encode()) % FAKE_DIMENSIONS] += 1
    return embedding_service.normalize(vectors)


@pytest.fixture
def fake_embeddings(monkeypatch):
    monkeypatch.setattr(embedding_service, "embed_texts", fake_embed_texts)


@pytest.fixture
def temp_storage(tmp_path, monkeypatch):
    """Temporary database and upload folder, so tests never touch your real data."""
    monkeypatch.setattr(config, "UPLOAD_DIR", tmp_path / "uploads")
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "test.db")
    init_db()


@pytest.fixture
def client(temp_storage, fake_embeddings):
    return TestClient(app)


@pytest.fixture
def add_document(temp_storage, fake_embeddings):
    """Returns a function that stores a fake document: one chunk per page."""

    def _add(filename, chunk_texts):
        document_id = f"doc-{filename}"
        chunks = [
            {
                "chunk_id": f"{document_id}_{index}",
                "document_id": document_id,
                "filename": filename,
                "page_number": index + 1,
                "chunk_index": index,
                "text": text,
            }
            for index, text in enumerate(chunk_texts)
        ]
        document = {
            "document_id": document_id,
            "filename": filename,
            "page_count": len(chunks),
            "chunk_count": len(chunks),
            "uploaded_at": "2026-01-01T00:00:00+00:00",
        }
        vectors = embedding_service.embed_texts(chunk_texts)
        document_service.save_document_and_chunks(document, chunks, vectors)
        return document

    return _add


@pytest.fixture
def sample_pdf():
    """First PDF found in sample_documents/. Skips the test if there is none."""
    pdfs = sorted(SAMPLE_DIR.glob("*.pdf"))
    if not pdfs:
        pytest.skip("Put a datasheet PDF in sample_documents/ to run this test.")
    return pdfs[0]


class FakeGenerator:
    """Stands in for the AI model. Set `.reply` and inspect `.calls` in tests."""

    def __init__(self):
        self.reply = "Fake answer."
        self.calls = []

    def __call__(self, messages):
        self.calls.append(messages)
        return self.reply


@pytest.fixture
def fake_generator(monkeypatch):
    generator = FakeGenerator()
    monkeypatch.setattr(generation_service, "generate_answer", generator)
    return generator
