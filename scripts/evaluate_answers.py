from argparse import ArgumentParser
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from rag_app.config import load_config
from rag_app.evaluation import AnswerEvaluationCase, evaluate_answers
from rag_app.llm import OpenAICompatibleChatModel
from rag_app.qa import AnswerResult, answer_question
from rag_app.retriever import Retriever
from rag_app.runtime import create_embedding_model, create_query_rewriter, create_reranker
from rag_app.vectorstore import ChromaVectorStore


class RagAnswerer:
    def __init__(self, *, retriever: Retriever, chat_model: OpenAICompatibleChatModel):
        self.retriever = retriever
        self.chat_model = chat_model

    def answer(self, question: str) -> AnswerResult:
        return answer_question(
            question=question,
            retriever=self.retriever,
            chat_model=self.chat_model,
        )


def main() -> None:
    parser = ArgumentParser(description="Evaluate RAG answer quality with JSONL cases.")
    parser.add_argument(
        "--cases",
        default="data/examples/answer_eval.jsonl",
        help="JSONL file with question, expected_answer_terms, and forbidden_terms fields.",
    )
    parser.add_argument("--top-k", type=int, default=None)
    parser.add_argument("--collection", default="rag_chunks")
    parser.add_argument(
        "--embedding",
        choices=["real", "deterministic"],
        default="real",
        help="Embedding mode. Must match the mode used during ingest.",
    )
    parser.add_argument(
        "--rerank",
        choices=["none", "keyword"],
        default="none",
        help="Optional reranking mode for retrieved chunks.",
    )
    parser.add_argument(
        "--rewrite",
        choices=["none", "rule"],
        default="none",
        help="Optional query rewrite mode before retrieval.",
    )
    args = parser.parse_args()

    config = load_config()
    if not config.llm_api_key:
        raise SystemExit("LLM_API_KEY is missing. Create .env from .env.example first.")

    top_k = args.top_k or config.top_k
    cases = _load_cases(Path(args.cases))
    store = ChromaVectorStore(
        persist_dir=config.chroma_dir,
        collection_name=args.collection,
        embedding_model=create_embedding_model(config, mode=args.embedding),
    )
    retriever = Retriever(
        store=store,
        top_k=top_k,
        reranker=create_reranker(args.rerank),
        query_rewriter=create_query_rewriter(args.rewrite),
    )
    chat_model = OpenAICompatibleChatModel(
        base_url=config.llm_base_url,
        api_key=config.llm_api_key,
        model=config.chat_model,
    )
    answerer = RagAnswerer(retriever=retriever, chat_model=chat_model)
    results = evaluate_answers(answerer, cases)

    passed_count = sum(1 for result in results if result.passed)
    total = len(results)
    print(f"cases: {total}")
    print(f"passed: {passed_count}")
    print(f"pass_rate: {passed_count / total:.2f}" if total else "pass_rate: 0.00")
    print(f"top_k: {top_k}")
    print(f"embedding: {args.embedding}")
    print(f"rerank: {args.rerank}")
    print(f"rewrite: {args.rewrite}")
    print()

    for index, result in enumerate(results, start=1):
        status = "PASS" if result.passed else "FAIL"
        print(f"[{index}] {status} question={result.case.question}")
        print(f"    has_citation: {result.has_citation}")
        print(f"    missing_terms: {', '.join(result.missing_terms) or 'none'}")
        print(
            "    forbidden_terms_found: "
            f"{', '.join(result.forbidden_terms_found) or 'none'}"
        )
        print(f"    answer: {result.answer_result.answer}")
        print()


def _load_cases(path: Path) -> list[AnswerEvaluationCase]:
    cases: list[AnswerEvaluationCase] = []
    with path.open(encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue
            payload = json.loads(line)
            cases.append(
                AnswerEvaluationCase(
                    question=payload["question"],
                    expected_answer_terms=list(payload["expected_answer_terms"]),
                    forbidden_terms=list(payload.get("forbidden_terms", [])),
                )
            )
    return cases


if __name__ == "__main__":
    main()
