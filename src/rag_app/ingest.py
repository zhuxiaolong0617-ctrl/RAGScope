from dataclasses import dataclass
import json
from pathlib import Path

from rag_app.loaders import load_documents
from rag_app.splitters import split_documents
from rag_app.types import Chunk
from rag_app.vectorstore import ChromaVectorStore


@dataclass(frozen=True)
class IngestSummary:
    document_count: int
    chunk_count: int


def ingest_path(
    path: str | Path,
    *,
    store: ChromaVectorStore,
    chunk_size: int,
    chunk_overlap: int,
    reset: bool = False,
    processed_output: str | Path | None = None,
) -> IngestSummary:
    if reset:
        store.reset()

    documents = load_documents(path)
    chunks = split_documents(
        documents,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    store.add_chunks(chunks)

    if processed_output is not None:
        _write_chunks_jsonl(chunks, Path(processed_output))

    return IngestSummary(document_count=len(documents), chunk_count=len(chunks))


def _write_chunks_jsonl(chunks: list[Chunk], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as file:
        for chunk in chunks:
            record = {"text": chunk.text, "metadata": chunk.metadata}
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
