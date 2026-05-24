import pytest

from rag_app.retriever import Retriever
from rag_app.types import RetrievedChunk


class FakeVectorStore:
    def __init__(self, chunks=None):
        self.calls = []
        self.chunks = chunks or [
            RetrievedChunk(
                text="retrieved text",
                metadata={"source": "notes.md", "chunk_index": 0},
                score=0.12,
            )
        ]

    def query(self, question: str, *, top_k: int):
        self.calls.append((question, top_k))
        return self.chunks


class FakeReranker:
    def __init__(self):
        self.calls = []

    def rerank(self, question, chunks):
        self.calls.append((question, chunks))
        return list(reversed(chunks))


class FakeRewriter:
    def __init__(self):
        self.calls = []

    def rewrite(self, question):
        self.calls.append(question)
        return f"rewritten: {question}"


def test_retriever_returns_chunks_from_vector_store():
    store = FakeVectorStore()
    retriever = Retriever(store=store, top_k=3)

    results = retriever.retrieve("What is RAG?")

    assert store.calls == [("What is RAG?", 3)]
    assert results == [
        RetrievedChunk(
            text="retrieved text",
            metadata={"source": "notes.md", "chunk_index": 0},
            score=0.12,
        )
    ]


def test_retriever_can_rerank_chunks():
    chunks = [
        RetrievedChunk(text="first", metadata={"chunk_index": 1}, score=0.1),
        RetrievedChunk(text="second", metadata={"chunk_index": 2}, score=0.2),
    ]
    store = FakeVectorStore(chunks=chunks)
    reranker = FakeReranker()
    retriever = Retriever(store=store, top_k=3, reranker=reranker)

    results = retriever.retrieve("What is RAG?")

    assert reranker.calls == [("What is RAG?", chunks)]
    assert [chunk.text for chunk in results] == ["second", "first"]


def test_retriever_can_rewrite_question_before_query_and_rerank():
    chunks = [
        RetrievedChunk(text="first", metadata={"chunk_index": 1}, score=0.1),
        RetrievedChunk(text="second", metadata={"chunk_index": 2}, score=0.2),
    ]
    store = FakeVectorStore(chunks=chunks)
    reranker = FakeReranker()
    rewriter = FakeRewriter()
    retriever = Retriever(
        store=store,
        top_k=3,
        reranker=reranker,
        query_rewriter=rewriter,
    )

    retriever.retrieve("original question")

    assert rewriter.calls == ["original question"]
    assert store.calls == [("rewritten: original question", 3)]
    assert reranker.calls == [("rewritten: original question", chunks)]


def test_retriever_rejects_invalid_top_k():
    with pytest.raises(ValueError, match="top_k"):
        Retriever(store=FakeVectorStore(), top_k=0)


def test_retriever_rejects_blank_question():
    retriever = Retriever(store=FakeVectorStore(), top_k=3)

    with pytest.raises(ValueError, match="question"):
        retriever.retrieve("  \n")
