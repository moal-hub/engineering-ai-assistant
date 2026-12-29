"""The cloud demo must still answer when its main Gemini model is slow or failing."""
import asyncio
import importlib.util
import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

INDEX = Path(__file__).resolve().parents[2] / "cloud" / "index.py"
MAIN, BACKUP = "gemini-4-hydrogen", "gemini-3.5-flash-lite"


def sse(*texts):
    chunks = [{"candidates": [{"content": {"parts": [{"text": t}]}}]} for t in texts]
    return "".join(f"data: {json.dumps(c)}\r\n\r\n" for c in chunks).encode()


@pytest.fixture
def ask(monkeypatch):
    """Ask the demo a question, with a scripted reply for each model."""
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", MAIN)
    monkeypatch.delenv("GEMINI_FALLBACK_MODEL", raising=False)
    monkeypatch.delenv("APP_ACCESS_CODE", raising=False)
    spec = importlib.util.spec_from_file_location("cloud_index", INDEX)
    index = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(index)
    index.ATTEMPTS = [(model, 0.2) for model, _ in index.ATTEMPTS]
    index.NEXT_CHUNK_WAIT = 0.2
    index.RETRY_PAUSE = 0
    real_client = httpx.AsyncClient

    def run(replies):
        sent = []

        async def handler(request):
            model = request.url.path.split("/")[-1].split(":")[0]
            sent.append((model, json.loads(request.content)))
            return await replies[model]()

        monkeypatch.setattr(index.httpx, "AsyncClient",
                            lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw))
        response = TestClient(index.app).post("/chat/stream", json={"message": "What is Ohm's law?"})
        events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]
        return events, sent

    return run


def answers(*texts):
    async def reply():
        return httpx.Response(200, content=sse(*texts))
    return reply


def fails(status):
    async def reply():
        return httpx.Response(status)
    return reply


def in_turn(*replies):
    remaining = list(replies)

    async def reply():
        return await remaining.pop(0)()
    return reply


async def hangs():
    await asyncio.sleep(30)


async def stops_halfway():
    async def body():
        yield sse("V = ")
        await asyncio.sleep(30)
    return httpx.Response(200, content=body())


def test_answer_is_streamed_with_low_thinking(ask):
    events, sent = ask({MAIN: answers("V = ", "IR")})
    assert [e["type"] for e in events] == ["token", "token", "done"]
    assert "".join(e.get("text", "") for e in events) == "V = IR"
    assert events[-1]["model"] == MAIN
    assert sent[0][1]["generationConfig"]["thinkingConfig"] == {"thinkingLevel": "LOW"}


@pytest.mark.parametrize("problem", [hangs, fails(503), fails(429), fails(404), answers()],
                         ids=["hangs", "overloaded", "quota", "model-gone", "empty"])
def test_backup_model_answers_when_main_model_fails(ask, problem):
    events, sent = ask({MAIN: problem, BACKUP: answers("V = IR")})
    assert [e["type"] for e in events] == ["token", "done"]
    assert events[-1]["model"] == BACKUP
    assert [model for model, _ in sent] == [MAIN, BACKUP]


def test_backup_model_is_retried_once(ask):
    events, sent = ask({MAIN: fails(503), BACKUP: in_turn(fails(503), answers("V = IR"))})
    assert [e["type"] for e in events] == ["token", "done"]
    assert [model for model, _ in sent] == [MAIN, BACKUP, BACKUP]


def test_clear_messages_when_both_models_fail(ask):
    events, _ = ask({MAIN: hangs, BACKUP: fails(503)})
    assert [e["type"] for e in events] == ["error"] and "busy" in events[0]["message"]
    events, _ = ask({MAIN: fails(429), BACKUP: fails(429)})
    assert [e["type"] for e in events] == ["error"] and "quota" in events[0]["message"]


def test_half_an_answer_is_reported_and_not_mixed_with_the_backup(ask):
    events, sent = ask({MAIN: stops_halfway, BACKUP: answers("V = IR")})
    assert [e["type"] for e in events] == ["token", "error"]
    assert "cut off" in events[-1]["message"]
    assert len(sent) == 1


def test_failure_log_does_not_contain_key_or_question(ask, capsys):
    ask({MAIN: fails(503), BACKUP: answers("V = IR")})
    log = capsys.readouterr().out
    assert "HTTP 503" in log
    assert "test-key" not in log and "Ohm" not in log
