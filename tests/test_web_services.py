import asyncio
from pathlib import Path

import pytest

from rag_app.types import RetrievedChunk
from rag_app.web.schemas import HistoryRecord
from rag_app.web.services import (
    SUPPORTED_UPLOAD_EXTENSIONS,
    WebRagService,
    serialize_retrieved_chunks,
)


class FakeUpload:
    def __init__(self, filename: str, content: bytes):
        self.filename = filename
        self._content = content

    async def read(self) -> bytes:
        return self._content


class FakeHistoryStore:
    def __init__(self):
        self.appended = []
        self.records = []
        self.updated = []

    def append(self, record):
        self.appended.append(record)

    def read_recent(self, *, limit=20):
        return self.records[:limit]

    def update_evaluation(self, record_id, evaluation):
        self.updated.append((record_id, evaluation))
        record = self.records[0].model_copy(update={"evaluation": evaluation})
        self.records[0] = record
        return record


class FakeStore:
    def count(self):
        return 1


class EmptyStore:
    def count(self):
        return 0


def test_upload_document_saves_supported_file(tmp_path):
    service = WebRagService(raw_dir=tmp_path / "raw", chroma_dir=tmp_path / "chroma")
    upload = FakeUpload("notes.md", b"# Notes")

    response = asyncio.run(service.save_upload(upload))

    saved_path = Path(response.saved_path)
    assert response.file_name == "notes.md"
    assert saved_path.exists()
    assert saved_path.read_bytes() == b"# Notes"
    assert response.status == "uploaded"


def test_upload_document_rejects_unsupported_file(tmp_path):
    service = WebRagService(raw_dir=tmp_path / "raw", chroma_dir=tmp_path / "chroma")
    upload = FakeUpload("notes.exe", b"bad")

    with pytest.raises(ValueError) as exc:
        asyncio.run(service.save_upload(upload))

    assert str(exc.value) == "只支持这些文件类型：.docx, .md, .pdf, .txt"


def test_has_ingestable_documents_ignores_gitkeep(tmp_path):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    (raw_dir / ".gitkeep").write_text("", encoding="utf-8")
    service = WebRagService(raw_dir=raw_dir, chroma_dir=tmp_path / "chroma")

    assert service.has_ingestable_documents() is False

    (raw_dir / "notes.md").write_text("# Notes", encoding="utf-8")

    assert service.has_ingestable_documents() is True


def test_supported_upload_extensions_are_explicit():
    assert SUPPORTED_UPLOAD_EXTENSIONS == {".docx", ".md", ".pdf", ".txt"}


def test_ingest_requires_uploading_documents_first(tmp_path):
    service = WebRagService(raw_dir=tmp_path / "raw", chroma_dir=tmp_path / "chroma")

    with pytest.raises(ValueError) as exc:
        service.ingest()

    assert str(exc.value) == "请先上传文档，再重建知识库。"


def test_chat_rejects_blank_question(tmp_path):
    service = WebRagService(raw_dir=tmp_path / "raw", chroma_dir=tmp_path / "chroma")

    with pytest.raises(ValueError) as exc:
        service.chat(question="   ")

    assert str(exc.value) == "问题不能为空。"


def test_chat_requires_non_empty_knowledge_base(monkeypatch, tmp_path):
    service = WebRagService(raw_dir=tmp_path / "raw", chroma_dir=tmp_path / "chroma")
    monkeypatch.setattr(service, "_create_store", lambda: EmptyStore())

    with pytest.raises(ValueError) as exc:
        service.chat(question="第8周的主作品集项目是什么？")

    assert str(exc.value) == "知识库为空，请先重建知识库。"


def test_serialize_retrieved_chunks_includes_scores_and_metadata():
    chunks = [
        RetrievedChunk(
            text="chunk text",
            metadata={
                "source": "data/raw/notes.md",
                "page": None,
                "chunk_index": 3,
                "rerank_score": 0.75,
            },
            score=0.12,
        )
    ]

    result = serialize_retrieved_chunks(chunks)

    assert result[0].rank == 1
    assert result[0].text == "chunk text"
    assert result[0].source == "data/raw/notes.md"
    assert result[0].page is None
    assert result[0].chunk_index == 3
    assert result[0].score == 0.12
    assert result[0].rerank_score == 0.75


def test_chat_saves_history_record(monkeypatch, tmp_path):
    history_store = FakeHistoryStore()
    service = WebRagService(
        raw_dir=tmp_path / "raw",
        chroma_dir=tmp_path / "chroma",
        history_store=history_store,
    )
    retrieved = [
        RetrievedChunk(
            text="第8周主项目是智能客服知识库助手。",
            metadata={"source": "plan.docx", "page": None, "chunk_index": 14},
            score=0.28,
        )
    ]

    monkeypatch.setattr(service, "_create_store", lambda: FakeStore())
    monkeypatch.setattr("rag_app.web.services.create_query_rewriter", lambda mode: None)
    monkeypatch.setattr("rag_app.web.services.create_reranker", lambda mode: None)
    monkeypatch.setattr("rag_app.web.services.Retriever", lambda **kwargs: object())
    monkeypatch.setattr(
        "rag_app.web.services.OpenAICompatibleChatModel",
        lambda **kwargs: object(),
    )
    monkeypatch.setattr(
        "rag_app.web.services.answer_question",
        lambda **kwargs: type(
            "Result",
            (),
            {
                "answer": "第8周主项目是智能客服知识库助手 [1]。",
                "sources": [{"source": "plan.docx", "page": None}],
                "retrieved_chunks": retrieved,
            },
        )(),
    )

    response = service.chat(question="第8周的主作品集项目是什么？", top_k=8)

    assert response.record_id is not None
    assert len(history_store.appended) == 1
    saved = history_store.appended[0]
    assert saved.id == response.record_id
    assert saved.question == "第8周的主作品集项目是什么？"
    assert saved.answer.startswith("第8周")
    assert saved.retrieved[0].chunk_index == 14
    assert saved.evaluation is None


def test_history_methods_delegate_to_store(tmp_path):
    history_store = FakeHistoryStore()
    record = HistoryRecord(
        id="record-1",
        created_at="2026-05-26T10:00:00+08:00",
        question="Q",
        answer="A [1]",
        sources=[{"source": "plan.docx", "page": None}],
        original_query="Q",
        rewritten_query="Q",
        retrieved=[],
        evaluation=None,
    )
    history_store.records = [record]
    service = WebRagService(
        raw_dir=tmp_path / "raw",
        chroma_dir=tmp_path / "chroma",
        history_store=history_store,
    )

    assert service.history(limit=20).records == [record]
    updated = service.update_history_evaluation("record-1", "PASS")

    assert updated.evaluation == "PASS"
    assert history_store.updated == [("record-1", "PASS")]
