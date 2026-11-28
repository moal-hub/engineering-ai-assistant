import numpy as np

from app.services import embedding_service, search_service, vector_store

VOLTAGE_TEXT = "The supply voltage range is 3.0 V to 3.6 V."
PACKAGE_TEXT = "The package is 18 mm by 25 mm."
TEMPERATURE_TEXT = "Operating temperature is -40 to 85 C."


def test_rank_by_similarity_returns_best_match_first():
    matrix = np.array([[1, 0], [0, 1], [0.7071, 0.7071]], dtype=np.float32)
    query = np.array([1, 0], dtype=np.float32)

    ranked = vector_store.rank_by_similarity(query, matrix, top_k=2)

    assert [index for index, _ in ranked] == [0, 2]
    assert ranked[0][1] > ranked[1][1]


def test_rank_by_similarity_handles_top_k_larger_than_data():
    matrix = np.array([[1, 0], [0, 1]], dtype=np.float32)
    ranked = vector_store.rank_by_similarity(np.array([1, 0], dtype=np.float32), matrix, top_k=10)
    assert len(ranked) == 2


def test_embeddings_survive_a_round_trip_through_sqlite(add_document):
    add_document("a.pdf", ["alpha beta", "gamma delta"])

    chunks, matrix = vector_store.load_all_embeddings()

    expected = embedding_service.embed_texts([chunk["text"] for chunk in chunks])
    assert matrix.shape == expected.shape
    assert np.allclose(matrix, expected)


def test_search_returns_most_relevant_chunk_first(add_document):
    add_document("sheet.pdf", [PACKAGE_TEXT, VOLTAGE_TEXT, TEMPERATURE_TEXT])

    results = search_service.search_chunks("what is the supply voltage range", top_k=3)

    assert results[0]["text"] == VOLTAGE_TEXT
    assert results[0]["filename"] == "sheet.pdf"
    assert results[0]["page_number"] == 2
    scores = [result["score"] for result in results]
    assert scores == sorted(scores, reverse=True)


def test_search_with_no_documents_returns_empty_list(temp_storage, fake_embeddings):
    assert search_service.search_chunks("anything", top_k=5) == []
