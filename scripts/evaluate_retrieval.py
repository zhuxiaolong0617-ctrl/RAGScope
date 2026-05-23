from argparse import ArgumentParser
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from rag_app.config import load_config
from rag_app.evaluation import EvaluationCase, evaluate_retrieval
from rag_app.retriever import Retriever
from rag_app.runtime import create_embedding_model
from rag_app.vectorstore import ChromaVectorStore


def main() -> None:
    parser = ArgumentParser(description="Evaluate retrieval quality with JSONL cases.")
    parser.add_argument(
        "--cases",
        default="data/examples/retrieval_eval.jsonl",
        help="JSONL file with question and expected_terms fields.",
    )
    parser.add_argument("--top-k", type=int, default=None)
    parser.add_argument("--collection", default="rag_chunks")
    parser.add_argument(
        "--embedding",
        choices=["real", "deterministic"],
        default="real",
        help="Embedding mode. Must match the mode used during ingest.",
    )
    args = parser.parse_args()

    config = load_config()
    top_k = args.top_k or config.top_k
    cases = _load_cases(Path(args.cases))

    store = ChromaVectorStore(
        persist_dir=config.chroma_dir,
        collection_name=args.collection,
        embedding_model=create_embedding_model(config, mode=args.embedding),
    )
    retriever = Retriever(store=store, top_k=top_k)
    results = evaluate_retrieval(retriever, cases)

    matched_count = sum(1 for result in results if result.matched)
    total = len(results)
    print(f"cases: {total}")
    print(f"matched: {matched_count}")
    print(f"hit_rate: {matched_count / total:.2f}" if total else "hit_rate: 0.00")
    print(f"top_k: {top_k}")
    print(f"embedding: {args.embedding}")
    print()

    for index, result in enumerate(results, start=1):
        status = "HIT" if result.matched else "MISS"
        print(f"[{index}] {status} rank={result.rank} question={result.case.question}")
        print(f"    expected_terms: {', '.join(result.case.expected_terms)}")
        if result.matched_chunk is not None:
            source = result.matched_chunk.metadata.get("source")
            chunk_index = result.matched_chunk.metadata.get("chunk_index")
            print(f"    matched_chunk: source={source} chunk={chunk_index}")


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


if __name__ == "__main__":
    main()
