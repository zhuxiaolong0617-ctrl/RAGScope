from pathlib import Path

from rag_app.embeddings import DeterministicEmbedding
from rag_app.ingest import IngestSummary, ingest_path
from rag_app.vectorstore import ChromaVectorStore


def test_ingest_path_loads_splits_embeds_and_stores_chunks(tmp_path):
    raw_file = tmp_path / "raw" / "notes.txt"
    raw_file.parent.mkdir()
    raw_file.write_text("abcdefghij", encoding="utf-8")
    store = ChromaVectorStore(
        persist_dir=tmp_path / "chroma",
        collection_name="ingest_test",
        embedding_model=DeterministicEmbedding(dimensions=8),
    )

    summary = ingest_path(
        raw_file,
        store=store,
        chunk_size=4,
        chunk_overlap=1,
        reset=False,
    )

    assert summary == IngestSummary(document_count=1, chunk_count=3)
    assert store.count() == 3


def test_ingest_path_reset_clears_existing_vector_store(tmp_path):
    first_file = tmp_path / "first.txt"
    second_file = tmp_path / "second.txt"
    first_file.write_text("abcdefghij", encoding="utf-8")
    second_file.write_text("xyz", encoding="utf-8")
    store = ChromaVectorStore(
        persist_dir=tmp_path / "chroma",
        collection_name="ingest_test",
        embedding_model=DeterministicEmbedding(dimensions=8),
    )

    ingest_path(first_file, store=store, chunk_size=4, chunk_overlap=1, reset=False)
    ingest_path(second_file, store=store, chunk_size=4, chunk_overlap=1, reset=True)

    assert store.count() == 1


def test_ingest_path_can_write_processed_chunks_jsonl(tmp_path):
    raw_file = tmp_path / "notes.txt"
    output_file = tmp_path / "processed" / "chunks.jsonl"
    raw_file.write_text("abcdef", encoding="utf-8")
    store = ChromaVectorStore(
        persist_dir=tmp_path / "chroma",
        collection_name="ingest_test",
        embedding_model=DeterministicEmbedding(dimensions=8),
    )

    summary = ingest_path(
        raw_file,
        store=store,
        chunk_size=3,
        chunk_overlap=0,
        reset=False,
        processed_output=output_file,
    )

    lines = output_file.read_text(encoding="utf-8").splitlines()
    assert summary.chunk_count == 2
    assert len(lines) == 2
    assert '"text": "abc"' in lines[0]
    assert '"text": "def"' in lines[1]
