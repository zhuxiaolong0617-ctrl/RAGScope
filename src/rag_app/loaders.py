from pathlib import Path

from rag_app.types import Document

try:
    from pypdf import PdfReader
except ImportError:  # pragma: no cover - exercised only when dependency is absent.
    PdfReader = None

try:
    from docx import Document as DocxDocument
except ImportError:  # pragma: no cover - exercised only when dependency is absent.
    DocxDocument = None


SUPPORTED_TEXT_SUFFIXES = {".md", ".txt"}
SUPPORTED_SUFFIXES = SUPPORTED_TEXT_SUFFIXES | {".pdf", ".docx"}


def load_documents(path: str | Path) -> list[Document]:
    document_path = Path(path)
    if not document_path.exists():
        raise FileNotFoundError(f"Document path does not exist: {document_path}")

    if document_path.is_dir():
        documents: list[Document] = []
        for file_path in sorted(document_path.iterdir()):
            if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_SUFFIXES:
                documents.extend(_load_file(file_path))
        return documents

    if document_path.suffix.lower() in SUPPORTED_SUFFIXES:
        return _load_file(document_path)

    raise ValueError(f"Unsupported document type: {document_path.suffix}")


def _load_file(path: Path) -> list[Document]:
    if path.suffix.lower() in SUPPORTED_TEXT_SUFFIXES:
        return _load_text_file(path)
    if path.suffix.lower() == ".pdf":
        return _load_pdf_file(path)
    if path.suffix.lower() == ".docx":
        return _load_docx_file(path)
    raise ValueError(f"Unsupported document type: {path.suffix}")


def _load_text_file(path: Path) -> list[Document]:
    return [
        Document(
            text=path.read_text(encoding="utf-8-sig"),
            metadata=_base_metadata(path, page=None),
        )
    ]


def _load_pdf_file(path: Path) -> list[Document]:
    if PdfReader is None:
        raise RuntimeError("PDF loading requires the pypdf package.")

    reader = PdfReader(str(path))
    documents: list[Document] = []
    for page_index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        documents.append(
            Document(
                text=text,
                metadata=_base_metadata(path, page=page_index),
            )
        )
    return documents


def _load_docx_file(path: Path) -> list[Document]:
    if DocxDocument is None:
        raise RuntimeError("DOCX loading requires the python-docx package.")

    docx = DocxDocument(str(path))
    paragraphs = [paragraph.text.strip() for paragraph in docx.paragraphs]
    text = "\n\n".join(paragraph for paragraph in paragraphs if paragraph)
    return [
        Document(
            text=text,
            metadata=_base_metadata(path, page=None),
        )
    ]


def _base_metadata(path: Path, page: int | None) -> dict[str, object]:
    return {
        "source": str(path),
        "file_name": path.name,
        "file_type": path.suffix.lower().lstrip("."),
        "page": page,
    }
