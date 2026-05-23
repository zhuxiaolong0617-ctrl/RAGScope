from dataclasses import dataclass
import re
from typing import Protocol

from rag_app.qa import AnswerResult
from rag_app.types import RetrievedChunk


class RetrievalModel(Protocol):
    def retrieve(self, question: str) -> list[RetrievedChunk]:
        raise NotImplementedError


class AnsweringModel(Protocol):
    def answer(self, question: str) -> AnswerResult:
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


@dataclass(frozen=True)
class AnswerEvaluationCase:
    question: str
    expected_answer_terms: list[str]
    forbidden_terms: list[str] | None = None


@dataclass(frozen=True)
class AnswerEvaluationResult:
    case: AnswerEvaluationCase
    answer_result: AnswerResult
    passed: bool
    missing_terms: list[str]
    has_citation: bool
    forbidden_terms_found: list[str]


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


def evaluate_answers(
    answerer: AnsweringModel,
    cases: list[AnswerEvaluationCase],
) -> list[AnswerEvaluationResult]:
    results: list[AnswerEvaluationResult] = []
    for case in cases:
        answer_result = answerer.answer(case.question)
        answer = answer_result.answer
        missing_terms = [
            term for term in case.expected_answer_terms if term not in answer
        ]
        forbidden_terms = case.forbidden_terms or []
        forbidden_terms_found = [term for term in forbidden_terms if term in answer]
        has_citation = bool(re.search(r"\[\d+\]", answer))
        passed = not missing_terms and not forbidden_terms_found and has_citation
        results.append(
            AnswerEvaluationResult(
                case=case,
                answer_result=answer_result,
                passed=passed,
                missing_terms=missing_terms,
                has_citation=has_citation,
                forbidden_terms_found=forbidden_terms_found,
            )
        )
    return results


def _contains_all_terms(text: str, terms: list[str]) -> bool:
    return all(term in text for term in terms)
