"""Talks to the local Ollama server (the 'Generation' step). No cloud, no API key."""
import json
import re

import httpx

from app import config
from app.exceptions import DocumentError


class ModelUnavailableError(DocumentError):
    status_code = 503


def friendly_error(error: Exception) -> str:
    if isinstance(error, httpx.ConnectError):
        return ("Ollama is not running. Start the Ollama app (or run `ollama serve`) "
                f"and try again. Expected at {config.OLLAMA_URL}.")
    if isinstance(error, httpx.HTTPStatusError) and error.response.status_code == 404:
        return f"The model was not found in Ollama. Install it with `ollama pull {config.OLLAMA_MODEL}`."
    if isinstance(error, httpx.TimeoutException):
        return "Ollama took too long to answer. Try a shorter question or a smaller model."
    return f"Ollama error: {error}"


def _payload(messages, model, temperature, max_tokens, stream):
    return {
        "model": model or config.OLLAMA_MODEL,
        "messages": messages,
        "stream": stream,
        "options": {
            "temperature": config.DEFAULT_TEMPERATURE if temperature is None else temperature,
            "num_predict": max_tokens or config.DEFAULT_MAX_TOKENS,
        },
    }


def generate_answer(messages: list[dict], model=None, temperature=None, max_tokens=None) -> str:
    """One complete answer (used by POST /ask)."""
    try:
        r = httpx.post(f"{config.OLLAMA_URL}/api/chat",
                       json=_payload(messages, model, temperature, max_tokens, False),
                       timeout=config.OLLAMA_TIMEOUT)
        r.raise_for_status()
    except httpx.HTTPError as error:
        raise ModelUnavailableError(friendly_error(error)) from error
    return r.json().get("message", {}).get("content", "")


def stream_chat(messages: list[dict], model=None, temperature=None, max_tokens=None):
    """Yield the answer piece by piece as Ollama produces it."""
    with httpx.stream("POST", f"{config.OLLAMA_URL}/api/chat",
                      json=_payload(messages, model, temperature, max_tokens, True),
                      timeout=config.OLLAMA_TIMEOUT) as r:
        if r.status_code >= 400:
            r.read()
            r.raise_for_status()
        for line in r.iter_lines():
            if line:
                piece = json.loads(line).get("message", {}).get("content", "")
                if piece:
                    yield piece


def list_models() -> list[str]:
    r = httpx.get(f"{config.OLLAMA_URL}/api/tags", timeout=3)
    r.raise_for_status()
    return [m["name"] for m in r.json().get("models", [])]
