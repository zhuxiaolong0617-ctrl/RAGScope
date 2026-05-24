from typing import Protocol

from rag_app.types import RetrievedChunk


class QueryableVectorStore(Protocol):
    def query(self, question: str, *, top_k: int) -> list[RetrievedChunk]:
        raise NotImplementedError


class Reranker(Protocol):
    def rerank(self, question: str, chunks: list[RetrievedChunk]) -> list[RetrievedChunk]:
        raise NotImplementedError


class QueryRewriter(Protocol):
    def rewrite(self, question: str) -> str:
        raise NotImplementedError


class Retriever:
    def __init__(
        self,
        *,
        store: QueryableVectorStore,
        top_k: int,
        reranker: Reranker | None = None,
        query_rewriter: QueryRewriter | None = None,
    ):
        if top_k <= 0:
            raise ValueError("top_k must be greater than 0.")
        self.store = store
        self.top_k = top_k
        self.reranker = reranker
        self.query_rewriter = query_rewriter

    def retrieve(self, question: str) -> list[RetrievedChunk]:
        if not question.strip():
            raise ValueError("question must not be blank.")
        retrieval_question = (
            self.query_rewriter.rewrite(question)
            if self.query_rewriter is not None
            else question
        )
        chunks = self.store.query(retrieval_question, top_k=self.top_k)
        if self.reranker is None:
            return chunks
        return self.reranker.rerank(retrieval_question, chunks)
