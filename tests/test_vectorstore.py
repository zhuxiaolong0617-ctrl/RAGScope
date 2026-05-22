from rag_app.types import Chunk
from rag_app.vectorstore import ChromaVectorStore


class KeywordEmbedding:
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        lowered = text.lower()
        if "apple" in lowered or "fruit" in lowered:
            return [1.0, 0.0]
        if "rocket" in lowered or "space" in lowered:
            return [0.0, 1.0]
        return [0.5, 0.5]


def test_chroma_vector_store_adds_and_queries_chunks(tmp_path):
    store = ChromaVectorStore(
        persist_dir=tmp_path / "chroma",
        collection_name="test_chunks",
        embedding_model=KeywordEmbedding(),
    )
    chunks = [
        Chunk(text="apple is a fruit", metadata={"source": "fruit.txt", "chunk_index": 0}),
        Chunk(text="rocket goes to space", metadata={"source": "space.txt", "chunk_index": 0}),
    ]

    store.add_chunks(chunks)
    results = store.query("apple question", top_k=1)

    assert len(results) == 1
    assert results[0].text == "apple is a fruit"
    assert results[0].metadata["source"] == "fruit.txt"
    assert isinstance(results[0].score, float)


def test_chroma_vector_store_reset_removes_existing_chunks(tmp_path):
    store = ChromaVectorStore(
        persist_dir=tmp_path / "chroma",
        collection_name="test_chunks",
        embedding_model=KeywordEmbedding(),
    )
    store.add_chunks(
        [Chunk(text="apple is a fruit", metadata={"source": "fruit.txt", "chunk_index": 0})]
    )

    assert store.count() == 1

    store.reset()

    assert store.count() == 0


def test_chroma_vector_store_rejects_empty_chunk_list(tmp_path):
    store = ChromaVectorStore(
        persist_dir=tmp_path / "chroma",
        collection_name="test_chunks",
        embedding_model=KeywordEmbedding(),
    )

    store.add_chunks([])

    assert store.count() == 0
