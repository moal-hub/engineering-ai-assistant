from fastapi import APIRouter

from app.models.ask import AskRequest, AskResponse
from app.services import rag_service

router = APIRouter(tags=["Ask"])


@router.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    """Answer a question using only the uploaded documents, and list the sources."""
    return rag_service.answer_question(request.question, request.top_k)
