def test_rejects_non_pdf_extension(client):
    response = client.post("/documents/upload", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert response.status_code == 415


def test_rejects_fake_pdf_with_wrong_content(client):
    response = client.post(
        "/documents/upload", files={"file": ("fake.pdf", b"just text", "application/pdf")}
    )
    assert response.status_code == 415


def test_rejects_corrupted_pdf(client):
    response = client.post(
        "/documents/upload",
        files={"file": ("broken.pdf", b"%PDF-1.4 this is not a real pdf", "application/pdf")},
    )
    assert response.status_code == 422


def test_rejects_file_that_is_too_large(client, monkeypatch):
    from app import config

    monkeypatch.setattr(config, "MAX_UPLOAD_BYTES", 10)
    response = client.post(
        "/documents/upload", files={"file": ("big.pdf", b"%PDF-" + b"x" * 100, "application/pdf")}
    )
    assert response.status_code == 413


def test_upload_without_file_is_rejected(client):
    assert client.post("/documents/upload").status_code == 422


def test_chunks_of_missing_document_returns_404(client):
    response = client.get("/documents/does-not-exist/chunks")
    assert response.status_code == 404


def test_failed_upload_leaves_no_files_or_records(client):
    from app import config

    client.post(
        "/documents/upload",
        files={"file": ("broken.pdf", b"%PDF-1.4 not real", "application/pdf")},
    )
    assert list(config.UPLOAD_DIR.glob("*")) == []
