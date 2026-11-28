import pytest

from app.services.chunking_service import create_chunks, split_text


def test_short_text_stays_in_one_chunk():
    assert split_text("hello world", chunk_size=100, overlap=20) == ["hello world"]


def test_long_text_is_split_and_respects_max_size():
    text = "word " * 500
    chunks = split_text(text, chunk_size=100, overlap=20)
    assert len(chunks) > 1
    assert all(len(chunk) <= 100 for chunk in chunks)


def test_neighbouring_chunks_overlap():
    text = " ".join(f"w{i}" for i in range(200))
    chunks = split_text(text, chunk_size=100, overlap=30)
    for first, second in zip(chunks, chunks[1:]):
        # the start of the next chunk must appear at the end of the previous one
        assert second[:10] in first


def test_overlap_larger_than_chunk_size_is_rejected():
    with pytest.raises(ValueError):
        split_text("some text", chunk_size=50, overlap=50)


def test_create_chunks_keeps_metadata_and_page_numbers():
    pages = [
        {"page_number": 1, "text": "First page text."},
        {"page_number": 3, "text": "Third page text."},
    ]
    chunks = create_chunks("doc-1", "sheet.pdf", pages)

    assert [c["page_number"] for c in chunks] == [1, 3]
    assert [c["chunk_id"] for c in chunks] == ["doc-1_0", "doc-1_1"]
    assert all(c["document_id"] == "doc-1" and c["filename"] == "sheet.pdf" for c in chunks)
