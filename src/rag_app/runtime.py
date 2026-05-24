from rag_app.config import AppConfig
from rag_app.embeddings import (
    DeterministicEmbedding,
    EmbeddingModel,
    OpenAICompatibleEmbedding,
)
from rag_app.reranker import KeywordReranker
from rag_app.retriever import Reranker
from rag_app.rewriter import QueryRewriter, RuleBasedQueryRewriter


def create_embedding_model(config: AppConfig, mode: str = "real") -> EmbeddingModel:
    if mode == "deterministic":
        return DeterministicEmbedding()
    if mode == "real":
        if not config.llm_api_key:
            raise ValueError("LLM_API_KEY is missing. Create .env from .env.example first.")
        return OpenAICompatibleEmbedding(
            base_url=config.llm_base_url,
            api_key=config.llm_api_key,
            model=config.embedding_model,
        )
    raise ValueError(f"Unknown embedding mode: {mode}")


def create_reranker(mode: str = "none") -> Reranker | None:
    if mode == "none":
        return None
    if mode == "keyword":
        return KeywordReranker()
    raise ValueError(f"Unknown rerank mode: {mode}")


def create_query_rewriter(mode: str = "none") -> QueryRewriter | None:
    if mode == "none":
        return None
    if mode == "rule":
        return RuleBasedQueryRewriter()
    raise ValueError(f"Unknown rewrite mode: {mode}")
