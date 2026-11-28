import json
import time

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app import config
from app.models.chat import ChatRequest
from app.services import generation_service, modes, prompt_builder, search_service

router = APIRouter(tags=["Chat"])


def _event(data: dict) -> str:
    return f"data: {json.dumps(data)}\n\n"


@router.get("/ollama/status")
def ollama_status():
    """Is Ollama running, and which models are installed?"""
    try:
        return {"connected": True, "models": generation_service.list_models(), "default": config.OLLAMA_MODEL}
    except Exception as error:
        return {"connected": False, "models": [], "default": config.OLLAMA_MODEL,
                "error": generation_service.friendly_error(error)}


@router.post("/chat/stream")
def chat_stream(req: ChatRequest):
    """Stream an answer as server-sent events: sources, then tokens, then done (with timing)."""

    def run():
        started = time.time()
        try:
            passages = []
            if req.document_ids or modes.wants_documents(req.mode):
                passages = [p for p in search_service.search_chunks(req.message, req.top_k, req.document_ids or None)
                            if p["score"] >= config.MIN_SIMILARITY_SCORE]
            if passages:
                yield _event({"type": "sources", "sources": [
                    {"n": i, "document_id": p["document_id"], "document": p["filename"], "page": p["page_number"]}
                    for i, p in enumerate(passages, 1)]})
                user = f"Context passages:\n\n{prompt_builder.format_passages(passages)}\n\nQuestion: {req.message}"
            elif req.mode == "document":
                yield _event({"type": "token", "text": config.NO_ANSWER_MESSAGE})
                yield _event({"type": "done", "seconds": round(time.time() - started, 2)})
                return
            else:
                user = req.message
            messages = [{"role": "system", "content": modes.system_prompt(req.mode, bool(passages))}]
            messages += [m.model_dump() for m in req.history[-10:]]
            messages.append({"role": "user", "content": user})
            for piece in generation_service.stream_chat(messages, req.model, req.temperature, req.max_tokens):
                yield _event({"type": "token", "text": piece})
            yield _event({"type": "done", "seconds": round(time.time() - started, 2),
                          "model": req.model or config.OLLAMA_MODEL})
        except Exception as error:
            yield _event({"type": "error", "message": generation_service.friendly_error(error)})

    return StreamingResponse(run(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
