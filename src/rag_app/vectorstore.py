from pathlib import Path
from typing import Any

import chromadb
from chromadb.config import Settings

from rag_app.embeddings import EmbeddingModel
from rag_app.types import Chunk, RetrievedChunk


class ChromaVectorStore:
    def __init__(
        self,
        *,
        persist_dir: str | Path,
        collection_name: str,
        embedding_model: EmbeddingModel,
    ):
        self.persist_dir = Path(persist_dir)
        self.collection_name = collection_name
        self.embedding_model = embedding_model
        self.client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(self, chunks: list[Chunk]) -> None:
        if not chunks:
            return

        texts = [chunk.text for chunk in chunks]
        embeddings = self.embedding_model.embed_documents(texts)
        ids = [_chunk_id(chunk, index) for index, chunk in enumerate(chunks)]
        metadatas = [_metadata_for_chroma(chunk.metadata) for chunk in chunks]

        self.collection.upsert(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    def query(self, question: str, *, top_k: int) -> list[RetrievedChunk]:
        if top_k <= 0:
            raise ValueError("top_k must be greater than 0.")

        result = self.collection.query(
            query_embeddings=[self.embedding_model.embed_query(question)],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        return [
            RetrievedChunk(
                text=document,
                metadata=metadata,
                score=float(distance),
            )
            for document, metadata, distance in zip(documents, metadatas, distances)
        ]

    def count(self) -> int:
        return self.collection.count()

    def reset(self) -> None:
        self.client.delete_collection(self.collection_name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )


def _chunk_id(chunk: Chunk, fallback_index: int) -> str:
    source = chunk.metadata.get("source", "unknown")
    page = chunk.metadata.get("page", "")
    chunk_index = chunk.metadata.get("chunk_index", fallback_index)
    return f"{source}:{page}:{chunk_index}"


def _metadata_for_chroma(metadata: dict[str, Any]) -> dict[str, str | int | float | bool]:
    cleaned: dict[str, str | int | float | bool] = {}
    for key, value in metadata.items():
        if value is None:
            continue
        if isinstance(value, (str, int, float, bool)):
            cleaned[key] = value
        else:
            cleaned[key] = str(value)
    return cleaned
