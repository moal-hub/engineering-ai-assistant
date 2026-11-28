from app import config


def test_delete_document(client, add_document):
    doc = add_document("a.pdf", ["alpha"])
    assert client.delete(f"/documents/{doc['document_id']}").status_code == 204
    assert client.get("/documents").json() == []


def test_delete_missing_document_is_404(client):
    assert client.delete("/documents/nope").status_code == 404


def test_list_documents(client, add_document):
    add_document("a.pdf", ["alpha"])
    assert [d["filename"] for d in client.get("/documents").json()] == ["a.pdf"]


def test_access_code_blocks_without_code(client, monkeypatch):
    monkeypatch.setattr(config, "ACCESS_CODE", "secret")
    assert client.get("/documents").status_code == 401
    assert client.get("/documents", headers={"X-Access-Code": "secret"}).status_code == 200
    assert client.get("/health").status_code == 200
