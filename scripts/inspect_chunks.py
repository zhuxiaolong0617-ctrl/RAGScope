from argparse import ArgumentParser
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from rag_app.config import load_config
from rag_app.loaders import load_documents
from rag_app.splitters import split_documents


def main() -> None:
    parser = ArgumentParser(description="Inspect chunks created from source documents.")
    parser.add_argument("--path", default="data/raw", help="File or directory to inspect.")
    parser.add_argument("--chunk-size", type=int, default=None)
    parser.add_argument("--chunk-overlap", type=int, default=None)
    parser.add_argument("--preview", type=int, default=120)
    args = parser.parse_args()

    config = load_config()
    chunk_size = args.chunk_size or config.chunk_size
    chunk_overlap = args.chunk_overlap
    if chunk_overlap is None:
        chunk_overlap = config.chunk_overlap

    documents = load_documents(args.path)
    chunks = split_documents(
        documents,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    print(f"documents: {len(documents)}")
    print(f"chunks: {len(chunks)}")
    print(f"chunk_size: {chunk_size}")
    print(f"chunk_overlap: {chunk_overlap}")
    print()

    for chunk in chunks:
        source = chunk.metadata.get("source")
        page = chunk.metadata.get("page")
        index = chunk.metadata.get("chunk_index")
        preview = chunk.text.replace("\n", " ")[: args.preview]
        print(f"[{index}] source={source} page={page}")
        print(f"    {preview}")


if __name__ == "__main__":
    main()
