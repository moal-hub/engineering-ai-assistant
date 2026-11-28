from fastapi import APIRouter

from app.models.health import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health_check():
    """Tiny endpoint used to check that the server is running."""
    return {"status": "healthy"}
