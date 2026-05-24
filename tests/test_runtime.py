from pathlib import Path

import pytest

from rag_app.config import AppConfig
from rag_app.embeddings import DeterministicEmbedding, OpenAICompatibleEmbedding
from rag_app.reranker import KeywordReranker
from rag_app.rewriter import RuleBasedQueryRewriter
from rag_app.runtime import create_embedding_model, create_reranker, create_query_rewriter


def _config(api_key: str = "secret") -> AppConfig:
    return AppConfig(
        llm_base_url="https://example.test/v1",
        llm_api_key=api_key,
        chat_model="qwen-flash",
        embedding_model="text-embedding-v4",
        chroma_dir=Path("data/chroma"),
        chunk_size=800,
        chunk_overlap=100,
        top_k=4,
    )


def test_create_embedding_model_returns_real_embedding_by_default():
    embedding = create_embedding_model(_config())

    assert isinstance(embedding, OpenAICompatibleEmbedding)


def test_create_embedding_model_can_return_deterministic_embedding():
    embedding = create_embedding_model(_config(), mode="deterministic")

    assert isinstance(embedding, DeterministicEmbedding)


def test_create_embedding_model_requires_api_key_for_real_embedding():
    with pytest.raises(ValueError, match="LLM_API_KEY is missing"):
        create_embedding_model(_config(api_key=""), mode="real")


def test_create_embedding_model_rejects_unknown_mode():
    with pytest.raises(ValueError, match="Unknown embedding mode"):
        create_embedding_model(_config(), mode="mystery")


def test_create_reranker_returns_none_by_default():
    assert create_reranker() is None


def test_create_reranker_can_return_keyword_reranker():
    assert isinstance(create_reranker("keyword"), KeywordReranker)


def test_create_reranker_rejects_unknown_mode():
    with pytest.raises(ValueError, match="Unknown rerank mode"):
        create_reranker("mystery")


def test_create_query_rewriter_returns_none_by_default():
    assert create_query_rewriter() is None


def test_create_query_rewriter_can_return_rule_based_rewriter():
    assert isinstance(create_query_rewriter("rule"), RuleBasedQueryRewriter)


def test_create_query_rewriter_rejects_unknown_mode():
    with pytest.raises(ValueError, match="Unknown rewrite mode"):
        create_query_rewriter("mystery")
