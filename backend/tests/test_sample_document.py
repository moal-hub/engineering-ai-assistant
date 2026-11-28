"""Tests that use a real datasheet you placed in sample_documents/."""
from app.services.pdf_service import extract_pages


def test_extract_pages_from_real_datasheet(sample_pdf):
    pages, page_count = extract_pages(sample_pdf)
    assert page_count >= 1
    assert len(pages) >= 1
    assert all(page["page_number"] >= 1 and page["text"] for page in pages)


def test_upload_real_datasheet_creates_chunks(client, sample_pdf):
    with open(sample_pdf, "rb") as file:
        response = client.post(
            "/documents/upload", files={"file": (sample_pdf.name, file, "application/pdf")}
        )
    assert response.status_code == 201
    document = response.json()
    assert document["filename"] == sample_pdf.name
    assert document["chunk_count"] > 0

    chunks = client.get(f"/documents/{document['document_id']}/chunks").json()
    assert len(chunks) == document["chunk_count"]
    assert all(chunk["page_number"] >= 1 for chunk in chunks)
    assert all(chunk["filename"] == sample_pdf.name for chunk in chunks)


def test_uploaded_datasheet_can_be_searched(client, sample_pdf):
    with open(sample_pdf, "rb") as file:
        document = client.post(
            "/documents/upload", files={"file": (sample_pdf.name, file, "application/pdf")}
        ).json()

    response = client.post("/search", json={"question": "supply voltage", "top_k": 3})

    assert response.status_code == 200
    results = response.json()["results"]
    assert 1 <= len(results) <= 3
    assert all(result["document_id"] == document["document_id"] for result in results)
