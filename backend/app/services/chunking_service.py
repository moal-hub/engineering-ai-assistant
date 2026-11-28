from app import config


def split_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Split text into overlapping pieces of at most `chunk_size` characters."""
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))

        # Avoid cutting a word in half: move `end` back to the last space
        # (only if that space is in the second half of the chunk).
        if end < len(text):
            last_space = text.rfind(" ", start, end)
            if last_space > start + chunk_size // 2:
                end = last_space

        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)

        if end >= len(text):
            break
        start = end - overlap  # step back so neighbouring chunks overlap

    return chunks


def create_chunks(document_id: str, filename: str, pages: list[dict]) -> list[dict]:
    """Chunk every page and attach metadata to each chunk."""
    chunks = []
    chunk_index = 0
    for page in pages:
        pieces = split_text(page["text"], config.CHUNK_SIZE, config.CHUNK_OVERLAP)
        for piece in pieces:
            chunks.append(
                {
                    "chunk_id": f"{document_id}_{chunk_index}",
                    "document_id": document_id,
                    "filename": filename,
                    "page_number": page["page_number"],
                    "chunk_index": chunk_index,
                    "text": piece,
                }
            )
            chunk_index += 1
    return chunks
