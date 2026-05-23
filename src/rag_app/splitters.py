import re

from rag_app.types import Chunk, Document


SECTION_HEADING_RE = re.compile(r"^([一二三四五六七八九十]+、|第\d+)")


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

        document_chunks = _split_paragraphs(text, chunk_size)
        if document_chunks is None:
            document_chunks = _split_fixed_windows(text, chunk_size, step)

        for chunk_index, (chunk_text, strategy) in enumerate(document_chunks):
            start = text.find(chunk_text)
            end = start + len(chunk_text) if start >= 0 else None
            metadata = {
                **document.metadata,
                "chunk_index": chunk_index,
                "chunk_start": start,
                "chunk_end": end,
                "chunk_strategy": strategy,
            }
            chunks.append(Chunk(text=chunk_text, metadata=metadata))

    return chunks


def _split_fixed_windows(
    text: str,
    chunk_size: int,
    step: int,
) -> list[tuple[str, str]]:
    chunks: list[tuple[str, str]] = []
    for start in range(0, len(text), step):
        end = min(start + chunk_size, len(text))
        chunk_text = text[start:end]
        if chunk_text:
            chunks.append((chunk_text, "fixed"))
        if end == len(text):
            break
    return chunks


def _split_paragraphs(text: str, chunk_size: int) -> list[tuple[str, str]] | None:
    paragraphs = [paragraph.strip() for paragraph in text.split("\n\n") if paragraph.strip()]
    if len(paragraphs) <= 1:
        return None

    chunks: list[tuple[str, str]] = []
    current: list[str] = []

    for paragraph in paragraphs:
        if len(paragraph) > chunk_size:
            if current:
                chunks.append(("\n\n".join(current), "paragraph"))
                current = []
            chunks.extend(_split_fixed_windows(paragraph, chunk_size, chunk_size))
            continue

        candidate = "\n\n".join([*current, paragraph]) if current else paragraph
        starts_new_section = bool(SECTION_HEADING_RE.match(paragraph))

        if current and (len(candidate) > chunk_size or starts_new_section):
            chunks.append(("\n\n".join(current), "paragraph"))
            current = [paragraph]
            continue

        current.append(paragraph)

    if current:
        chunks.append(("\n\n".join(current), "paragraph"))

    return chunks
