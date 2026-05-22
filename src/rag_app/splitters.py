from rag_app.types import Chunk, Document


def split_documents(
    documents: list[Document],
    *,
    chunk_size: int,
    chunk_overlap: int,
) -> list[Chunk]:
    if chunk_size <= 0 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "chunk_size and chunk_overlap must satisfy: "
            "chunk_size > 0 and 0 <= chunk_overlap < chunk_size."
        )

    chunks: list[Chunk] = []
    step = chunk_size - chunk_overlap

    for document in documents:
        text = document.text.strip()
        if not text:
            continue

        chunk_index = 0
        for start in range(0, len(text), step):
            end = min(start + chunk_size, len(text))
            chunk_text = text[start:end]
            if not chunk_text:
                continue

            metadata = {
                **document.metadata,
                "chunk_index": chunk_index,
                "chunk_start": start,
                "chunk_end": end,
            }
            chunks.append(Chunk(text=chunk_text, metadata=metadata))
            chunk_index += 1

            if end == len(text):
                break

    return chunks
