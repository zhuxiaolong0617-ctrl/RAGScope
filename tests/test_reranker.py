from rag_app.reranker import KeywordReranker
from rag_app.types import RetrievedChunk


def test_keyword_reranker_moves_stronger_keyword_match_first():
    chunks = [
        RetrievedChunk(
            text="week 8 has a displayable project.",
            metadata={"chunk_index": 26},
            score=0.1,
        ),
        RetrievedChunk(
            text="week 8 portfolio project recommends a knowledge base assistant.",
            metadata={"chunk_index": 14},
            score=0.2,
        ),
    ]

    reranked = KeywordReranker().rerank("week 8 portfolio project", chunks)

    assert [chunk.metadata["chunk_index"] for chunk in reranked] == [14, 26]
    assert reranked[0].metadata["rerank_score"] > reranked[1].metadata["rerank_score"]


def test_keyword_reranker_preserves_original_order_when_scores_tie():
    chunks = [
        RetrievedChunk(text="alpha", metadata={"chunk_index": 1}, score=0.1),
        RetrievedChunk(text="beta", metadata={"chunk_index": 2}, score=0.2),
    ]

    reranked = KeywordReranker().rerank("zzz", chunks)

    assert [chunk.metadata["chunk_index"] for chunk in reranked] == [1, 2]
    assert [chunk.metadata["rerank_score"] for chunk in reranked] == [0.0, 0.0]
