from app import config
from app.services import rag_service

VOLTAGE = "The supply voltage range is 3.0 V to 3.6 V."
PACKAGE = "The package is 18 mm by 25 mm."


def passage(document_id, filename, page):
    return {"document_id": document_id, "filename": filename, "page_number": page, "text": "x"}


# ---- parsing the model's answer ----

def test_extract_citation_numbers_handles_common_formats():
    assert rag_service.extract_citation_numbers("A [1]. B [2][3]. C [1, 3].", 3) == [1, 2, 3]


def test_extract_citation_numbers_ignores_invented_or_invalid_numbers():
    assert rag_service.extract_citation_numbers("A [9]. B [0]. C [x].", 3) == []


def test_remove_citation_markers_leaves_clean_text():
    text = "The range is 3.0 V to 3.6 V [2]. Idle current is low [1][3]."
    assert rag_service.remove_citation_markers(text) == (
        "The range is 3.0 V to 3.6 V. Idle current is low."
    )


def test_sources_are_deduplicated_by_document_and_page_in_order():
    passages = [
        passage("d1", "a.pdf", 5),
        passage("d1", "a.pdf", 5),
        passage("d2", "b.pdf", 1),
    ]
    assert rag_service.build_sources(passages) == [
        {"document": "a.pdf", "page": 5},
        {"document": "b.pdf", "page": 1},
    ]


def test_response_lists_only_cited_passages():
    passages = [passage("d1", "a.pdf", 1), passage("d1", "a.pdf", 2), passage("d2", "b.pdf", 7)]

    response = rag_service.build_response("Answer from the second one [2].", passages)

    assert response == {"answer": "Answer from the second one.", "sources": [{"document": "a.pdf", "page": 2}]}


def test_response_falls_back_to_all_passages_when_model_cites_nothing():
    passages = [passage("d1", "a.pdf", 1), passage("d2", "b.pdf", 7)]

    response = rag_service.build_response("An answer without citations.", passages)

    assert len(response["sources"]) == 2


def test_no_answer_reply_has_no_sources():
    passages = [passage("d1", "a.pdf", 1)]

    response = rag_service.build_response(f"{config.NO_ANSWER_MESSAGE} [1]", passages)

    assert response == {"answer": config.NO_ANSWER_MESSAGE, "sources": []}


# ---- the whole pipeline ----

def test_pipeline_sends_retrieved_text_and_question_to_the_model(add_document, fake_generator):
    add_document("sheet.pdf", [PACKAGE, VOLTAGE])
    fake_generator.reply = "The range is 3.0 V to 3.6 V [1]."

    response = rag_service.answer_question("supply voltage range", top_k=2)

    prompt = fake_generator.calls[0][1]["content"]
    assert VOLTAGE in prompt
    assert "Question: supply voltage range" in prompt
    assert response["sources"] == [{"document": "sheet.pdf", "page": 2}]


def test_no_documents_means_no_model_call_and_cannot_determine(temp_storage, fake_embeddings, fake_generator):
    response = rag_service.answer_question("supply voltage", top_k=5)

    assert response == {"answer": config.NO_ANSWER_MESSAGE, "sources": []}
    assert fake_generator.calls == []


def test_low_scoring_passages_are_not_sent_to_the_model(add_document, fake_generator, monkeypatch):
    add_document("sheet.pdf", [VOLTAGE, PACKAGE])
    monkeypatch.setattr(config, "MIN_SIMILARITY_SCORE", 0.3)
    fake_generator.reply = "It is 3.0 V to 3.6 V [1]."

    rag_service.answer_question("supply voltage range", top_k=2)

    prompt = fake_generator.calls[0][1]["content"]
    assert VOLTAGE in prompt
    assert PACKAGE not in prompt


def test_when_nothing_passes_the_threshold_the_model_is_not_called(add_document, fake_generator, monkeypatch):
    add_document("sheet.pdf", [VOLTAGE])
    monkeypatch.setattr(config, "MIN_SIMILARITY_SCORE", 0.99)

    response = rag_service.answer_question("pizza toppings", top_k=2)

    assert response["answer"] == config.NO_ANSWER_MESSAGE
    assert fake_generator.calls == []
