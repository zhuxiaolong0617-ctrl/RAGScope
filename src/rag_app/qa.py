from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from rag_app.generator import assemble_prompt, extract_sources
from rag_app.types import RetrievedChunk


class ChunkRetriever(Protocol):
    def retrieve(self, question: str) -> list[RetrievedChunk]:
        raise NotImplementedError


class ChatModel(Protocol):
    def generate(self, prompt: str) -> str:
        raise NotImplementedError


@dataclass(frozen=True)
class AnswerResult:
    question: str
    answer: str
    sources: list[dict[str, object]]
    retrieved_chunks: list[RetrievedChunk]
    prompt: str


def answer_question(
    *,
    question: str,
    retriever: ChunkRetriever,
    chat_model: ChatModel,
    prompt_path: str | Path = "prompts/rag_qa.md",
) -> AnswerResult:
    if not question.strip():
        raise ValueError("question must not be blank.")

    chunks = retriever.retrieve(question)
    prompt = assemble_prompt(
        question=question,
        chunks=chunks,
        prompt_path=prompt_path,
    )
    answer = chat_model.generate(prompt)

    return AnswerResult(
        question=question,
        answer=answer,
        sources=extract_sources(chunks),
        retrieved_chunks=chunks,
        prompt=prompt,
    )
