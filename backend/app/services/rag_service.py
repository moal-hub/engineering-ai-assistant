"""The RAG pipeline: retrieve -> build prompt -> generate -> attach sources."""
import re

from app import config
from app.services import generation_service, prompt_builder, search_service

# Matches [1], [12] and also [1, 2]
CITATION_PATTERN = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


def answer_question(question: str, top_k: int) -> dict:
    # 1. RETRIEVAL: find the most relevant chunks
    results = search_service.search_chunks(question, top_k)
    passages = [r for r in results if r["score"] >= config.MIN_SIMILARITY_SCORE]
    if not passages:
        return {"answer": config.NO_ANSWER_MESSAGE, "sources": []}  # no model call needed

    # 2. AUGMENTATION: put the chunks and the question into a prompt
    messages = prompt_builder.build_messages(question, passages)

    # 3. GENERATION: the AI model writes the answer
    raw_answer = generation_service.generate_answer(messages)

    return build_response(raw_answer, passages)


def build_response(raw_answer: str, passages: list[dict]) -> dict:
    """Turn the model's raw text into {answer, sources}."""
    if not raw_answer.strip() or config.NO_ANSWER_MESSAGE in raw_answer:
        return {"answer": config.NO_ANSWER_MESSAGE, "sources": []}

    cited_numbers = extract_citation_numbers(raw_answer, len(passages))
    # If the model cited nothing valid, fall back to all passages it was given.
    used_passages = [passages[n - 1] for n in cited_numbers] if cited_numbers else passages

    return {
        "answer": remove_citation_markers(raw_answer),
        "sources": build_sources(used_passages),
    }


def extract_citation_numbers(answer_text: str, passage_count: int) -> list[int]:
    """Return the valid passage numbers cited in the answer, sorted. Ignores made-up ones."""
    numbers = set()
    for group in CITATION_PATTERN.findall(answer_text):
        for part in group.split(","):
            number = int(part)
            if 1 <= number <= passage_count:
                numbers.add(number)
    return sorted(numbers)


def remove_citation_markers(text: str) -> str:
    """Delete markers like [1] from the answer text and tidy the spacing."""
    cleaned = CITATION_PATTERN.sub("", text)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r" +([.,;:!?])", r"\1", cleaned)
    return cleaned.strip()


def build_sources(passages: list[dict]) -> list[dict]:
    """One entry per (document, page), keeping the order of relevance."""
    sources = []
    seen = set()
    for passage in passages:
        key = (passage["document_id"], passage["page_number"])
        if key not in seen:
            seen.add(key)
            sources.append({"document": passage["filename"], "page": passage["page_number"]})
    return sources
