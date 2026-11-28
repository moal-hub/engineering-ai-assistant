from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import hmac

from app import config
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.database import init_db
from app.exceptions import DocumentError
from app.routes import ask, chat, documents, health, search


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # runs once when the server starts
    yield


app = FastAPI(
    title="Engineering AI Documentation Assistant",
    description="Upload engineering PDFs and ask questions about them.",
    version="0.6.0",
    lifespan=lifespan,
)


@app.exception_handler(DocumentError)
async def document_error_handler(request: Request, error: DocumentError):
    """Turn our custom errors into clean JSON responses with the right status code."""
    return JSONResponse(status_code=error.status_code, content={"detail": error.message})


@app.middleware("http")
async def access_code_guard(request: Request, call_next):
    """Protect the data routes with APP_ACCESS_CODE (if one is set). The web page itself stays public."""
    protected = request.url.path.startswith(("/documents", "/ask", "/search", "/chat", "/ollama"))
    if config.ACCESS_CODE and protected:
        given = request.headers.get("x-access-code", "")
        if not hmac.compare_digest(given, config.ACCESS_CODE):
            return JSONResponse(status_code=401, content={"detail": "Access code required."})
    return await call_next(request)


app.include_router(health.router)
app.include_router(documents.router)
app.include_router(search.router)
app.include_router(ask.router)
app.include_router(chat.router)

# The web app (phone + computer). Mounted last so it never hides the API routes.
FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
