from fastapi import APIRouter, File, UploadFile
from fastapi.responses import FileResponse

from app import config

from app.models.document import ChunkResponse, DocumentResponse
from app.services import document_service

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentResponse, status_code=201)
def upload_document(file: UploadFile = File(...)):
    """Upload a PDF, extract its text and split it into chunks."""
    contents = file.file.read()
    return document_service.process_upload(file.filename or "", contents)


@router.get("/{document_id}/chunks", response_model=list[ChunkResponse])
def list_document_chunks(document_id: str):
    """Show the chunks of a document (useful for checking that extraction worked)."""
    document_service.get_document(document_id)  # raises 404 if it doesn't exist
    return document_service.get_chunks(document_id)


@router.get("", response_model=list[DocumentResponse])
def list_documents():
    """List all uploaded documents (newest first)."""
    return document_service.list_documents()


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: str):
    """Remove a document and everything derived from it."""
    document_service.delete_document(document_id)


@router.get("/{document_id}/file")
def get_document_file(document_id: str):
    """Serve the original PDF so the web app can show it next to the chat."""
    document_service.get_document(document_id)
    return FileResponse(config.UPLOAD_DIR / f"{document_id}.pdf", media_type="application/pdf")
