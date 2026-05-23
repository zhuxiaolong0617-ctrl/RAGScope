import re

from rag_app.types import RetrievedChunk


class KeywordReranker:
    def rerank(self, question: str, chunks: list[RetrievedChunk]) -> list[RetrievedChunk]:
        query_features = _features(question)
        scored_chunks: list[tuple[int, float, RetrievedChunk]] = []

        for original_index, chunk in enumerate(chunks):
            chunk_features = _features(chunk.text)
            score = _overlap_score(query_features, chunk_features)
            metadata = {**chunk.metadata, "rerank_score": score}
            scored_chunks.append(
                (
                    original_index,
                    score,
                    RetrievedChunk(
                        text=chunk.text,
                        metadata=metadata,
                        score=chunk.score,
                    ),
                )
            )

        scored_chunks.sort(key=lambda item: (-item[1], item[0]))
        return [chunk for _, _, chunk in scored_chunks]


def _features(text: str) -> set[str]:
    normalized = text.lower()
    words = set(re.findall(r"[a-z0-9]+", normalized))
    cjk_chars = re.findall(r"[\u4e00-\u9fff]", normalized)
    cjk_bigrams = {
        "".join(cjk_chars[index : index + 2])
        for index in range(len(cjk_chars) - 1)
    }
    return words | cjk_bigrams


def _overlap_score(query_features: set[str], chunk_features: set[str]) -> float:
    if not query_features:
        return 0.0
    return len(query_features & chunk_features) / len(query_features)
