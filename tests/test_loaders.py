from pathlib import Path

import pytest

from rag_app.loaders import load_documents
from rag_app.types import Document


def test_load_txt_file_as_single_document(tmp_path):
    source = tmp_path / "notes.txt"
    source.write_text("RAG uses retrieval before generation.", encoding="utf-8")

    documents = load_documents(source)

    assert documents == [
        Document(
            text="RAG uses retrieval before generation.",
            metadata={
                "source": str(source),
                "file_name": "notes.txt",
                "file_type": "txt",
                "page": None,
            },
        )
    ]


def test_load_text_file_strips_utf8_bom(tmp_path):
    source = tmp_path / "windows.txt"
    source.write_text("RAG on Windows", encoding="utf-8-sig")

    documents = load_documents(source)

    assert documents[0].text == "RAG on Windows"


def test_load_markdown_file_as_single_document(tmp_path):
    source = tmp_path / "rag.md"
    source.write_text("# RAG\n\nA retriever finds useful chunks.", encoding="utf-8")

    documents = load_documents(source)

    assert len(documents) == 1
    assert documents[0].text == "# RAG\n\nA retriever finds useful chunks."
    assert documents[0].metadata["source"] == str(source)
    assert documents[0].metadata["file_name"] == "rag.md"
    assert documents[0].metadata["file_type"] == "md"
    assert documents[0].metadata["page"] is None


def test_load_docx_file_as_single_document(tmp_path, monkeypatch):
    source = tmp_path / "plan.docx"
    source.write_bytes(b"fake docx content for loader test")

    class FakeParagraph:
        def __init__(self, text):
            self.text = text

    class FakeDocxDocument:
        def __init__(self, path):
            assert path == str(source)
            self.paragraphs = [
                FakeParagraph("Week 1: RAG basics"),
                FakeParagraph("   "),
                FakeParagraph("Week 2: embeddings"),
            ]

    monkeypatch.setattr("rag_app.loaders.DocxDocument", FakeDocxDocument, raising=False)

    documents = load_documents(source)

    assert documents == [
        Document(
            text="Week 1: RAG basics\n\nWeek 2: embeddings",
            metadata={
                "source": str(source),
                "file_name": "plan.docx",
                "file_type": "docx",
                "page": None,
            },
        )
    ]


def test_load_directory_reads_supported_files_in_stable_order(tmp_path):
    (tmp_path / "b.txt").write_text("second", encoding="utf-8")
    (tmp_path / "a.md").write_text("first", encoding="utf-8")
    (tmp_path / "ignored.csv").write_text("ignored", encoding="utf-8")

    documents = load_documents(tmp_path)

    assert [Path(doc.metadata["source"]).name for doc in documents] == [
        "a.md",
        "b.txt",
    ]
    assert [doc.text for doc in documents] == ["first", "second"]


def test_load_documents_rejects_missing_path(tmp_path):
    missing = tmp_path / "missing.txt"

    with pytest.raises(FileNotFoundError, match="Document path does not exist"):
        load_documents(missing)


def test_load_documents_rejects_unsupported_file(tmp_path):
    source = tmp_path / "table.csv"
    source.write_text("name,value", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported document type"):
        load_documents(source)


def test_load_pdf_file_uses_one_document_per_page(tmp_path, monkeypatch):
    source = tmp_path / "guide.pdf"
    source.write_bytes(b"%PDF fake content for loader test")

    class FakePage:
        def __init__(self, text):
            self._text = text

        def extract_text(self):
            return self._text

    class FakeReader:
        def __init__(self, path):
            assert path == str(source)
            self.pages = [FakePage("page one"), FakePage("page two")]

    monkeypatch.setattr("rag_app.loaders.PdfReader", FakeReader)

    documents = load_documents(source)

    assert documents == [
        Document(
            text="page one",
            metadata={
                "source": str(source),
                "file_name": "guide.pdf",
                "file_type": "pdf",
                "page": 1,
            },
        ),
        Document(
            text="page two",
            metadata={
                "source": str(source),
                "file_name": "guide.pdf",
                "file_type": "pdf",
                "page": 2,
            },
        ),
    ]
