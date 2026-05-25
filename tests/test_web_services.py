import asyncio
from pathlib import Path

import pytest

from rag_app.types import RetrievedChunk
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

    assert ".docx, .md, .pdf, .txt" in str(exc.value)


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
