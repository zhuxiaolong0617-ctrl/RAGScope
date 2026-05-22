from typing import Protocol

from rag_app.types import RetrievedChunk


class QueryableVectorStore(Protocol):
    def query(self, question: str, *, top_k: int) -> list[RetrievedChunk]:
        raise NotImplementedError


class Retriever:
    def __init__(self, *, store: QueryableVectorStore, top_k: int):
        if top_k <= 0:
            raise ValueError("top_k must be greater than 0.")
        self.store = store
        self.top_k = top_k

    def retrieve(self, question: str) -> list[RetrievedChunk]:
        if not question.strip():
            raise ValueError("question must not be blank.")
        return self.store.query(question, top_k=self.top_k)
