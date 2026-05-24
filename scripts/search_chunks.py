from argparse import ArgumentParser
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from rag_app.config import load_config
from rag_app.retriever import Retriever
from rag_app.runtime import create_embedding_model, create_query_rewriter, create_reranker
from rag_app.vectorstore import ChromaVectorStore


def main() -> None:
    parser = ArgumentParser(description="Search chunks from the local Chroma store.")
    parser.add_argument("question", help="Question to retrieve chunks for.")
    parser.add_argument("--top-k", type=int, default=None)
    parser.add_argument("--collection", default="rag_chunks")
    parser.add_argument("--preview", type=int, default=200)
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
    top_k = args.top_k or config.top_k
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
    results = retriever.retrieve(args.question)

    print(f"question: {args.question}")
    print(f"top_k: {top_k}")
    print(f"embedding: {args.embedding}")
    print(f"rerank: {args.rerank}")
    print(f"rewrite: {args.rewrite}")
    print(f"results: {len(results)}")
    print()

    for index, chunk in enumerate(results, start=1):
        source = chunk.metadata.get("source")
        page = chunk.metadata.get("page")
        chunk_index = chunk.metadata.get("chunk_index")
        rerank_score = chunk.metadata.get("rerank_score")
        preview = chunk.text.replace("\n", " ")[: args.preview]
        score_text = f"score={chunk.score:.4f}"
        if rerank_score is not None:
            score_text += f" rerank_score={rerank_score:.4f}"
        print(f"[{index}] {score_text} source={source} page={page} chunk={chunk_index}")
        print(f"    {preview}")


if __name__ == "__main__":
    main()
