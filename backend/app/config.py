"""Central place for settings, so no magic numbers are scattered around the code."""
import os
from pathlib import Path

# backend/ folder (this file is backend/app/config.py, so go up two levels)
BASE_DIR = Path(__file__).resolve().parent.parent

UPLOAD_DIR = BASE_DIR / "uploads"
DATABASE_PATH = BASE_DIR / "data" / "app.db"
MODEL_CACHE_DIR = BASE_DIR / "models_cache"  # where the embedding model is downloaded

MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # 25 MB

# Chunking settings (measured in characters)
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

# Embedding model (runs locally on your CPU, no account or API key needed)
EMBEDDING_MODEL_NAME = "BAAI/bge-small-en-v1.5"

# Search settings
DEFAULT_TOP_K = 5
MAX_TOP_K = 20

# Question answering (RAG) settings
# Passages scoring below this are NOT sent to the AI model. 0.0 means "off".
# The right value depends on the embedding model, so we measure it with real
# questions instead of guessing (see the Stage 4 testing checklist).
MIN_SIMILARITY_SCORE = 0.0

# The exact sentence the AI model must use when the documents don't contain the answer.
NO_ANSWER_MESSAGE = "I cannot determine the answer from the uploaded documents."


# --- Local AI (Ollama, runs on your computer: no API key, no cost) ---
def _load_env_file() -> None:
    """Tiny .env reader (no extra package needed). Real environment variables win."""
    env_file = BASE_DIR.parent / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


_load_env_file()
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:7b")
DEFAULT_TEMPERATURE = 0.3
DEFAULT_MAX_TOKENS = 1024
OLLAMA_TIMEOUT = 300  # seconds; a 7B model on CPU can be slow

# If set, every API call must send this code (header X-Access-Code). Set it when hosting online.
ACCESS_CODE = os.environ.get("APP_ACCESS_CODE", "")
