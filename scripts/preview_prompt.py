from argparse import ArgumentParser
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from rag_app.config import load_config
from rag_app.generator import assemble_prompt, extract_sources
from rag_app.retriever import Retriever
from rag_app.runtime import create_embedding_model, create_query_rewriter, create_reranker
from rag_app.vectorstore import ChromaVectorStore


def main() -> None:
    parser = ArgumentParser(description="Preview the RAG prompt without calling an LLM.")
    parser.add_argument("question", help="Question to assemble a prompt for.")
    parser.add_argument("--top-k", type=int, default=None)
    parser.add_argument("--collection", default="rag_chunks")
    parser.add_argument("--prompt", default="prompts/rag_qa.md")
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
    chunks = retriever.retrieve(args.question)
    prompt = assemble_prompt(
        question=args.question,
        chunks=chunks,
        prompt_path=args.prompt,
    )

    print(prompt)
    print()
    print("Sources:")
    for source in extract_sources(chunks):
        print(f"- {source['source']} page={source['page']}")


if __name__ == "__main__":
    main()
