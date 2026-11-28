import pytest


def test_search_returns_ranked_results_with_sources(client, add_document):
    add_document(
        "sheet.pdf",
        [
            "The package is 18 mm by 25 mm.",
            "The supply voltage range is 3.0 V to 3.6 V.",
            "Operating temperature is -40 to 85 C.",
        ],
    )

    response = client.post("/search", json={"question": "supply voltage range", "top_k": 2})

    assert response.status_code == 200
    body = response.json()
    assert body["question"] == "supply voltage range"
    assert len(body["results"]) == 2
    best = body["results"][0]
    assert best["filename"] == "sheet.pdf"
    assert best["page_number"] == 2
    assert "3.0 V" in best["text"]
    assert isinstance(best["score"], float)


def test_search_with_empty_database_returns_empty_results(client):
    response = client.post("/search", json={"question": "supply voltage"})
    assert response.status_code == 200
    assert response.json()["results"] == []


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"question": ""},
        {"question": "   "},
        {"question": "x" * 1001},
        {"question": "voltage", "top_k": 0},
        {"question": "voltage", "top_k": 1000},
        {"question": "voltage", "top_k": "many"},
    ],
)
def test_invalid_search_requests_are_rejected(client, payload):
    assert client.post("/search", json=payload).status_code == 422
