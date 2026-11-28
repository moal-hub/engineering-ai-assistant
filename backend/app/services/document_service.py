import uuid
from datetime import datetime, timezone

import numpy as np

from app import config
from app.database import db_connection
from app.exceptions import (
    DocumentNotFoundError,
    FileTooLargeError,
    UnsupportedFileTypeError,
)
from app.services import embedding_service, vector_store
from app.services.chunking_service import create_chunks
from app.services.pdf_service import extract_pages


def validate_pdf_upload(filename: str, contents: bytes) -> None:
    """Reject anything that is not a PDF or is too large."""
    if not filename.lower().endswith(".pdf"):
        raise UnsupportedFileTypeError("Only .pdf files are supported.")
    if len(contents) > config.MAX_UPLOAD_BYTES:
        max_mb = config.MAX_UPLOAD_BYTES // (1024 * 1024)
        raise FileTooLargeError(f"File is too large. Maximum size is {max_mb} MB.")
    # Real PDFs always start with "%PDF-". This catches renamed non-PDF files.
    if not contents.startswith(b"%PDF-"):
        raise UnsupportedFileTypeError("This file is not a valid PDF.")


def process_upload(original_filename: str, contents: bytes) -> dict:
    """Validate, store, extract, chunk, embed and save one uploaded PDF."""
    validate_pdf_upload(original_filename, contents)

    document_id = str(uuid.uuid4())
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    # Stored under the UUID, never under the user's filename (avoids name clashes
    # and unsafe file names). The original name is kept in the database.
    pdf_path = config.UPLOAD_DIR / f"{document_id}.pdf"
    pdf_path.write_bytes(contents)

    try:
        pages, page_count = extract_pages(pdf_path)
        chunks = create_chunks(document_id, original_filename, pages)
        vectors = embedding_service.embed_texts([chunk["text"] for chunk in chunks])
        document = {
            "size_bytes": len(contents),
            "document_id": document_id,
            "filename": original_filename,
            "page_count": page_count,
            "chunk_count": len(chunks),
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
        }
        save_document_and_chunks(document, chunks, vectors)
    except Exception:
        pdf_path.unlink(missing_ok=True)  # don't leave orphan files behind
        raise

    return document


def save_document_and_chunks(document: dict, chunks: list[dict], vectors: np.ndarray) -> None:
    """Save the document, its chunks and their embeddings in ONE transaction."""
    with db_connection() as connection:
        connection.execute(
            "INSERT INTO documents (document_id, filename, page_count, chunk_count, uploaded_at) "
            "VALUES (:document_id, :filename, :page_count, :chunk_count, :uploaded_at)",
            document,
        )
        connection.executemany(
            "INSERT INTO chunks (chunk_id, document_id, filename, page_number, chunk_index, text) "
            "VALUES (:chunk_id, :document_id, :filename, :page_number, :chunk_index, :text)",
            chunks,
        )
        vector_store.insert_embeddings(connection, chunks, vectors)


def get_document(document_id: str) -> dict:
    with db_connection() as connection:
        row = connection.execute(
            "SELECT * FROM documents WHERE document_id = ?", (document_id,)
        ).fetchone()
    if row is None:
        raise DocumentNotFoundError("Document not found.")
    return dict(row)


def get_chunks(document_id: str) -> list[dict]:
    with db_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM chunks WHERE document_id = ? ORDER BY chunk_index", (document_id,)
        ).fetchall()
    return [dict(row) for row in rows]


def list_documents() -> list[dict]:
    with db_connection() as connection:
        rows = connection.execute("SELECT * FROM documents ORDER BY uploaded_at DESC").fetchall()
    docs = [dict(row) for row in rows]
    for doc in docs:
        path = config.UPLOAD_DIR / f"{doc['document_id']}.pdf"
        doc["size_bytes"] = path.stat().st_size if path.exists() else 0
    return docs


def delete_document(document_id: str) -> None:
    """Delete a document, its chunks and embeddings (cascade) and its stored PDF."""
    get_document(document_id)  # raises 404 if missing
    with db_connection() as connection:
        connection.execute("DELETE FROM documents WHERE document_id = ?", (document_id,))
    (config.UPLOAD_DIR / f"{document_id}.pdf").unlink(missing_ok=True)
