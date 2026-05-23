from dataclasses import dataclass
from typing import Protocol

from rag_app.types import RetrievedChunk


class RetrievalModel(Protocol):
    def retrieve(self, question: str) -> list[RetrievedChunk]:
        raise NotImplementedError


@dataclass(frozen=True)
class EvaluationCase:
    question: str
    expected_terms: list[str]


@dataclass(frozen=True)
class EvaluationResult:
    case: EvaluationCase
    matched: bool
    rank: int | None
    matched_chunk: RetrievedChunk | None
    retrieved_chunks: list[RetrievedChunk]


@dataclass(frozen=True)
class EvaluationSummary:
    total: int
    matched: int
    hit_rate: float
    average_rank: float | None


def evaluate_retrieval(
    retriever: RetrievalModel,
    cases: list[EvaluationCase],
) -> list[EvaluationResult]:
    results: list[EvaluationResult] = []
    for case in cases:
        chunks = retriever.retrieve(case.question)
        rank = None
        matched_chunk = None

        for index, chunk in enumerate(chunks, start=1):
            if _contains_all_terms(chunk.text, case.expected_terms):
                rank = index
                matched_chunk = chunk
                break

        results.append(
            EvaluationResult(
                case=case,
                matched=matched_chunk is not None,
                rank=rank,
                matched_chunk=matched_chunk,
                retrieved_chunks=chunks,
            )
        )
    return results


def summarize_results(results: list[EvaluationResult]) -> EvaluationSummary:
    total = len(results)
    matched_results = [result for result in results if result.matched]
    matched = len(matched_results)
    ranks = [result.rank for result in matched_results if result.rank is not None]
    average_rank = sum(ranks) / len(ranks) if ranks else None
    return EvaluationSummary(
        total=total,
        matched=matched,
        hit_rate=matched / total if total else 0.0,
        average_rank=average_rank,
    )


def _contains_all_terms(text: str, terms: list[str]) -> bool:
    return all(term in text for term in terms)
