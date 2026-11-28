import pytest

from app import config


def test_ask_returns_answer_and_sources(client, add_document, fake_generator):
    add_document(
        "esp32.pdf",
        ["The package is 18 mm by 25 mm.", "The supply voltage range is 3.0 V to 3.6 V."],
    )
    fake_generator.reply = "The device supports 3.0 V to 3.6 V [2]."

    response = client.post("/ask", json={"question": "What supply voltage range?"})

    assert response.status_code == 200
    assert response.json() == {
        "answer": "The device supports 3.0 V to 3.6 V.",
        "sources": [{"document": "esp32.pdf", "page": 2}],
    }


def test_ask_with_no_documents_says_it_cannot_determine(client, fake_generator):
    response = client.post("/ask", json={"question": "What supply voltage?"})

    assert response.status_code == 200
    assert response.json() == {"answer": config.NO_ANSWER_MESSAGE, "sources": []}


def test_ask_works_end_to_end_with_the_placeholder_generator(client, add_document):
    add_document("sheet.pdf", ["The supply voltage range is 3.0 V to 3.6 V."])

    body = client.post("/ask", json={"question": "supply voltage range"}).json()

    assert "Placeholder" in body["answer"]
    assert "3.0 V to 3.6 V" in body["answer"]
    assert body["sources"] == [{"document": "sheet.pdf", "page": 1}]


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"question": ""},
        {"question": "   "},
        {"question": "x" * 1001},
        {"question": "voltage", "top_k": 0},
        {"question": "voltage", "top_k": 1000},
    ],
)
def test_invalid_ask_requests_are_rejected(client, payload):
    assert client.post("/ask", json=payload).status_code == 422
