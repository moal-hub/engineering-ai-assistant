import httpx

from app.services import generation_service


def _stream(monkeypatch, pieces=None, error=None):
    def fake(*args, **kwargs):
        if error:
            raise error
        yield from pieces
    monkeypatch.setattr(generation_service, "stream_chat", fake)


def test_stream_sends_tokens_and_timing(client, monkeypatch):
    _stream(monkeypatch, ["Hel", "lo"])
    text = client.post("/chat/stream", json={"message": "hi", "mode": "general"}).text
    assert '"Hel"' in text and '"lo"' in text and '"done"' in text and "seconds" in text


def test_stream_reports_ollama_down_clearly(client, monkeypatch):
    _stream(monkeypatch, error=httpx.ConnectError("refused"))
    text = client.post("/chat/stream", json={"message": "hi"}).text
    assert '"error"' in text and "Ollama is not running" in text


def test_document_mode_without_documents_refuses(client, monkeypatch):
    _stream(monkeypatch, ["should not be called"])
    text = client.post("/chat/stream", json={"message": "spec?", "mode": "document"}).text
    assert "should not be called" not in text and '"done"' in text


def test_stream_with_documents_sends_sources(client, monkeypatch, add_document):
    doc = add_document("a.pdf", ["alpha beta"])
    _stream(monkeypatch, ["ok [1]"])
    body = {"message": "alpha", "mode": "document", "document_ids": [doc["document_id"]]}
    text = client.post("/chat/stream", json=body).text
    assert '"sources"' in text and "a.pdf" in text


def test_ollama_status_when_down(client, monkeypatch):
    def boom():
        raise httpx.ConnectError("refused")
    monkeypatch.setattr(generation_service, "list_models", boom)
    data = client.get("/ollama/status").json()
    assert data["connected"] is False and "Ollama" in data["error"]
