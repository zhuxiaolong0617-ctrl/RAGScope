from argparse import ArgumentParser
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from rag_app.config import load_config
from rag_app.evaluation import EvaluationCase, evaluate_retrieval, summarize_results
from rag_app.retriever import Retriever
from rag_app.runtime import create_embedding_model, create_query_rewriter, create_reranker
from rag_app.vectorstore import ChromaVectorStore


def main() -> None:
    parser = ArgumentParser(description="Evaluate retrieval quality with JSONL cases.")
    parser.add_argument(
        "--cases",
        default="data/examples/retrieval_eval.jsonl",
        help="JSONL file with question and expected_terms fields.",
    )
    parser.add_argument("--top-k", type=int, default=None)
    parser.add_argument(
        "--top-k-values",
        default=None,
        help="Comma-separated top-k values for comparison, for example: 1,2,4.",
    )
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
    top_k_values = _top_k_values(args.top_k_values, args.top_k, config.top_k)
    cases = _load_cases(Path(args.cases))

    store = ChromaVectorStore(
        persist_dir=config.chroma_dir,
        collection_name=args.collection,
        embedding_model=create_embedding_model(config, mode=args.embedding),
    )
    for run_index, top_k in enumerate(top_k_values, start=1):
        retriever = Retriever(
            store=store,
            top_k=top_k,
            reranker=create_reranker(args.rerank),
            query_rewriter=create_query_rewriter(args.rewrite),
        )
        results = evaluate_retrieval(retriever, cases)
        _print_results(
            results,
            top_k=top_k,
            embedding=args.embedding,
            rerank=args.rerank,
            rewrite=args.rewrite,
        )
        if run_index < len(top_k_values):
            print()


def _load_cases(path: Path) -> list[EvaluationCase]:
    cases: list[EvaluationCase] = []
    with path.open(encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            payload = json.loads(line)
            cases.append(
                EvaluationCase(
                    question=payload["question"],
                    expected_terms=list(payload["expected_terms"]),
                )
            )
    return cases


def _top_k_values(raw_values: str | None, top_k: int | None, default: int) -> list[int]:
    if raw_values:
        values = [int(value.strip()) for value in raw_values.split(",") if value.strip()]
    else:
        values = [top_k or default]
    if not values or any(value <= 0 for value in values):
        raise ValueError("top-k values must be positive integers.")
    return values


def _print_results(
    results,
    *,
    top_k: int,
    embedding: str,
    rerank: str,
    rewrite: str,
) -> None:
    summary = summarize_results(results)
    print(f"cases: {summary.total}")
    print(f"matched: {summary.matched}")
    print(f"hit_rate: {summary.hit_rate:.2f}")
    average_rank = (
        f"{summary.average_rank:.2f}" if summary.average_rank is not None else "n/a"
    )
    print(f"average_rank: {average_rank}")
    print(f"top_k: {top_k}")
    print(f"embedding: {embedding}")
    print(f"rerank: {rerank}")
    print(f"rewrite: {rewrite}")
    print()

    for index, result in enumerate(results, start=1):
        status = "HIT" if result.matched else "MISS"
        print(f"[{index}] {status} rank={result.rank} question={result.case.question}")
        print(f"    expected_terms: {', '.join(result.case.expected_terms)}")
        if result.matched_chunk is not None:
            source = result.matched_chunk.metadata.get("source")
            chunk_index = result.matched_chunk.metadata.get("chunk_index")
            print(f"    matched_chunk: source={source} chunk={chunk_index}")


if __name__ == "__main__":
    main()
