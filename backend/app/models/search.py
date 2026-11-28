from pydantic import BaseModel, ConfigDict, Field

from app import config


class SearchRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)  # "   " becomes "" and is rejected

    question: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=config.DEFAULT_TOP_K, ge=1, le=config.MAX_TOP_K)


class SearchResult(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    page_number: int
    text: str
    score: float


class SearchResponse(BaseModel):
    question: str
    results: list[SearchResult]
