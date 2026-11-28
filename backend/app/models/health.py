from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Describes the exact shape of the JSON returned by GET /health."""
    status: str
