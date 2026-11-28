from fastapi import APIRouter

from app.models.search import SearchRequest, SearchResponse
from app.services import search_service

router = APIRouter(tags=["Search"])


@router.post("/search", response_model=SearchResponse)
def search(request: SearchRequest):
    """Return the document chunks most similar in meaning to the question."""
    results = search_service.search_chunks(request.question, request.top_k)
    return {"question": request.question, "results": results}
