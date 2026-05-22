from pathlib import Path

from rag_app.types import RetrievedChunk


def assemble_context(chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return "No retrieved context."

    sections: list[str] = []
    for index, chunk in enumerate(chunks, start=1):
        source = chunk.metadata.get("source")
        page = chunk.metadata.get("page")
        chunk_index = chunk.metadata.get("chunk_index")
        header = (
            f"[{index}] source={source} page={page} "
            f"chunk={chunk_index} score={chunk.score:.4f}"
        )
        sections.append(f"{header}\n{chunk.text}")
    return "\n\n".join(sections)


def assemble_prompt(
    *,
    question: str,
    chunks: list[RetrievedChunk],
    prompt_path: str | Path = "prompts/rag_qa.md",
) -> str:
    template = Path(prompt_path).read_text(encoding="utf-8")
    return template.format(context=assemble_context(chunks), question=question)


def extract_sources(chunks: list[RetrievedChunk]) -> list[dict[str, object]]:
    sources: list[dict[str, object]] = []
    seen: set[tuple[object, object]] = set()
    for chunk in chunks:
        source = chunk.metadata.get("source")
        page = chunk.metadata.get("page")
        key = (source, page)
        if key in seen:
            continue
        seen.add(key)
        sources.append({"source": source, "page": page})
    return sources
