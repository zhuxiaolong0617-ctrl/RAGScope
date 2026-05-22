from argparse import ArgumentParser
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from rag_app.config import load_config
from rag_app.ingest import ingest_path
from rag_app.runtime import create_embedding_model
from rag_app.vectorstore import ChromaVectorStore


def main() -> None:
    parser = ArgumentParser(description="Ingest documents into the local Chroma store.")
    parser.add_argument("--path", default="data/raw", help="File or directory to ingest.")
    parser.add_argument("--chunk-size", type=int, default=None)
    parser.add_argument("--chunk-overlap", type=int, default=None)
    parser.add_argument("--reset", action="store_true", help="Clear Chroma before ingesting.")
    parser.add_argument(
        "--save-chunks",
        action="store_true",
        help="Save processed chunks to data/processed/chunks.jsonl.",
    )
    parser.add_argument(
        "--collection",
        default="rag_chunks",
        help="Chroma collection name.",
    )
    parser.add_argument(
        "--embedding",
        choices=["real", "deterministic"],
        default="real",
        help="Embedding mode. Use deterministic only for offline learning tests.",
    )
    args = parser.parse_args()

    config = load_config()
    chunk_size = args.chunk_size or config.chunk_size
    chunk_overlap = args.chunk_overlap
    if chunk_overlap is None:
        chunk_overlap = config.chunk_overlap

    embedding = create_embedding_model(config, mode=args.embedding)
    store = ChromaVectorStore(
        persist_dir=config.chroma_dir,
        collection_name=args.collection,
        embedding_model=embedding,
    )
    processed_output = Path("data/processed/chunks.jsonl") if args.save_chunks else None

    summary = ingest_path(
        args.path,
        store=store,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        reset=args.reset,
        processed_output=processed_output,
    )

    print("Ingest complete")
    print(f"documents: {summary.document_count}")
    print(f"chunks: {summary.chunk_count}")
    print(f"collection: {args.collection}")
    print(f"chroma_dir: {config.chroma_dir}")
    embedding_label = (
        config.embedding_model if args.embedding == "real" else "local deterministic"
    )
    print(f"embedding: {args.embedding} ({embedding_label})")


if __name__ == "__main__":
    main()
