from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import UploadFile

from rag_app.config import AppConfig, load_config
from rag_app.ingest import ingest_path
from rag_app.llm import OpenAICompatibleChatModel
from rag_app.qa import answer_question
from rag_app.retriever import Retriever
from rag_app.runtime import create_embedding_model, create_query_rewriter, create_reranker
from rag_app.vectorstore import ChromaVectorStore
from rag_app.web.history import JsonlHistoryStore
from rag_app.web.schemas import (
    ChatResponse,
    HistoryRecord,
    HistoryResponse,
    IngestResponse,
    RetrievedChunkResponse,
    UploadResponse,
)


SUPPORTED_UPLOAD_EXTENSIONS = {".docx", ".md", ".pdf", ".txt"}
DEFAULT_COLLECTION_NAME = "rag_chunks"
DEFAULT_EMBEDDING_MODE = "real"
DEFAULT_RERANK_MODE = "keyword"
DEFAULT_REWRITE_MODE = "rule"


class WebRagService:
    def __init__(
        self,
        *,
        raw_dir: str | Path = "data/raw",
        chroma_dir: str | Path | None = None,
        collection_name: str = DEFAULT_COLLECTION_NAME,
        embedding_mode: str = DEFAULT_EMBEDDING_MODE,
        rerank_mode: str = DEFAULT_RERANK_MODE,
        rewrite_mode: str = DEFAULT_REWRITE_MODE,
        config: AppConfig | None = None,
        history_store: JsonlHistoryStore | None = None,
    ):
        self.config = config or load_config()
        self.raw_dir = Path(raw_dir)
        self.chroma_dir = (
            Path(chroma_dir) if chroma_dir is not None else self.config.chroma_dir
        )
        self.collection_name = collection_name
        self.embedding_mode = embedding_mode
        self.rerank_mode = rerank_mode
        self.rewrite_mode = rewrite_mode
        self.history_store = history_store or JsonlHistoryStore()

    async def save_upload(self, upload: UploadFile) -> UploadResponse:
        file_name = Path(upload.filename or "").name
        extension = Path(file_name).suffix.lower()
        if not file_name or extension not in SUPPORTED_UPLOAD_EXTENSIONS:
            allowed = ", ".join(sorted(SUPPORTED_UPLOAD_EXTENSIONS))
            raise ValueError(f"只支持这些文件类型：{allowed}")

        self.raw_dir.mkdir(parents=True, exist_ok=True)
        destination = self.raw_dir / file_name
        destination.write_bytes(await upload.read())

        return UploadResponse(file_name=file_name, saved_path=str(destination))

    def has_ingestable_documents(self) -> bool:
        if not self.raw_dir.exists():
            return False
        return any(
            path.is_file() and path.suffix.lower() in SUPPORTED_UPLOAD_EXTENSIONS
            for path in self.raw_dir.iterdir()
        )

    def ingest(self) -> IngestResponse:
        if not self.has_ingestable_documents():
            raise ValueError("请先上传文档，再重建知识库。")

        store = self._create_store()
        summary = ingest_path(
            self.raw_dir,
            store=store,
            chunk_size=self.config.chunk_size,
            chunk_overlap=self.config.chunk_overlap,
            reset=True,
        )

        return IngestResponse(
            document_count=summary.document_count,
            chunk_count=summary.chunk_count,
            chunk_size=self.config.chunk_size,
            chunk_overlap=self.config.chunk_overlap,
            embedding_mode=self.embedding_mode,
            chroma_dir=str(self.chroma_dir),
        )

    def chat(self, *, question: str, top_k: int | None = None) -> ChatResponse:
        if not question.strip():
            raise ValueError("问题不能为空。")

        store = self._create_store()
        if store.count() == 0:
            raise ValueError("知识库为空，请先重建知识库。")

        query_rewriter = create_query_rewriter(self.rewrite_mode)
        rewritten_query = (
            query_rewriter.rewrite(question)
            if query_rewriter is not None
            else question
        )
        retriever = Retriever(
            store=store,
            top_k=top_k or self.config.top_k,
            reranker=create_reranker(self.rerank_mode),
            query_rewriter=query_rewriter,
        )
        chat_model = OpenAICompatibleChatModel(
            base_url=self.config.llm_base_url,
            api_key=self.config.llm_api_key,
            model=self.config.chat_model,
        )
        result = answer_question(
            question=question,
            retriever=retriever,
            chat_model=chat_model,
        )
        retrieved = serialize_retrieved_chunks(result.retrieved_chunks)
        record = HistoryRecord(
            id=_new_record_id(),
            created_at=_now_iso(),
            question=question,
            answer=result.answer,
            sources=result.sources,
            original_query=question,
            rewritten_query=rewritten_query,
            retrieved=retrieved,
            evaluation=None,
        )
        self.history_store.append(record)

        return ChatResponse(
            record_id=record.id,
            answer=result.answer,
            sources=result.sources,
            original_query=question,
            rewritten_query=rewritten_query,
            retrieved=retrieved,
        )

    def history(self, *, limit: int = 20) -> HistoryResponse:
        return HistoryResponse(records=self.history_store.read_recent(limit=limit))

    def update_history_evaluation(
        self,
        record_id: str,
        evaluation: str | None,
    ) -> HistoryRecord:
        return self.history_store.update_evaluation(record_id, evaluation)

    def _create_store(self) -> ChromaVectorStore:
        return ChromaVectorStore(
            persist_dir=self.chroma_dir,
            collection_name=self.collection_name,
            embedding_model=create_embedding_model(self.config, mode=self.embedding_mode),
        )


def serialize_retrieved_chunks(chunks: list[Any]) -> list[RetrievedChunkResponse]:
    serialized = []
    for rank, chunk in enumerate(chunks, start=1):
        metadata = chunk.metadata
        rerank_score = metadata.get("rerank_score")
        serialized.append(
            RetrievedChunkResponse(
                rank=rank,
                text=chunk.text,
                source=metadata.get("source"),
                page=metadata.get("page"),
                chunk_index=metadata.get("chunk_index"),
                score=chunk.score,
                rerank_score=float(rerank_score) if rerank_score is not None else None,
            )
        )
    return serialized


def _now_iso() -> str:
    return datetime.now(_CHINA_TIMEZONE).isoformat(timespec="seconds")


def _new_record_id() -> str:
    timestamp = datetime.now(_CHINA_TIMEZONE).strftime("%Y%m%d-%H%M%S")
    return f"{timestamp}-{uuid4().hex[:8]}"


_CHINA_TIMEZONE = timezone(timedelta(hours=8))
