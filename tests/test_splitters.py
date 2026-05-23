import pytest

from rag_app.splitters import split_documents
from rag_app.types import Chunk, Document


def test_short_document_becomes_single_chunk_with_metadata():
    document = Document(
        text="short text",
        metadata={"source": "notes.md", "file_type": "md", "page": None},
    )

    chunks = split_documents([document], chunk_size=50, chunk_overlap=10)

    assert chunks == [
        Chunk(
            text="short text",
            metadata={
                "source": "notes.md",
                "file_type": "md",
                "page": None,
                "chunk_index": 0,
                "chunk_start": 0,
                "chunk_end": 10,
                "chunk_strategy": "fixed",
            },
        )
    ]


def test_long_document_uses_fixed_size_windows_with_overlap():
    document = Document(text="abcdefghij", metadata={"source": "letters.txt"})

    chunks = split_documents([document], chunk_size=4, chunk_overlap=1)

    assert [chunk.text for chunk in chunks] == ["abcd", "defg", "ghij"]
    assert [chunk.metadata["chunk_start"] for chunk in chunks] == [0, 3, 6]
    assert [chunk.metadata["chunk_end"] for chunk in chunks] == [4, 7, 10]
    assert [chunk.metadata["chunk_index"] for chunk in chunks] == [0, 1, 2]
    assert all(chunk.metadata["source"] == "letters.txt" for chunk in chunks)


def test_paragraph_document_keeps_paragraphs_together_when_possible():
    document = Document(
        text="Title\n\nFirst paragraph\n\nSecond paragraph",
        metadata={"source": "plan.docx"},
    )

    chunks = split_documents([document], chunk_size=30, chunk_overlap=5)

    assert [chunk.text for chunk in chunks] == [
        "Title\n\nFirst paragraph",
        "Second paragraph",
    ]
    assert [chunk.metadata["chunk_strategy"] for chunk in chunks] == [
        "paragraph",
        "paragraph",
    ]


def test_week_heading_starts_a_new_paragraph_chunk():
    document = Document(
        text=(
            "总体策略\n\n"
            "前期建立AI认知。\n\n"
            "七、第5周：模型应用与API能力\n\n"
            "周五：RAG入门\n\n"
            "输出：RAG流程图"
        ),
        metadata={"source": "plan.docx"},
    )

    chunks = split_documents([document], chunk_size=80, chunk_overlap=10)

    assert chunks[0].text == "总体策略\n\n前期建立AI认知。"
    assert chunks[1].text.startswith("七、第5周：模型应用与API能力")
    assert "周五：RAG入门" in chunks[1].text


def test_multiple_documents_have_independent_chunk_indexes():
    documents = [
        Document(text="abcdef", metadata={"source": "a.txt"}),
        Document(text="uvwxyz", metadata={"source": "b.txt"}),
    ]

    chunks = split_documents(documents, chunk_size=3, chunk_overlap=0)

    assert [(chunk.metadata["source"], chunk.metadata["chunk_index"]) for chunk in chunks] == [
        ("a.txt", 0),
        ("a.txt", 1),
        ("b.txt", 0),
        ("b.txt", 1),
    ]


def test_empty_or_whitespace_document_is_skipped():
    documents = [
        Document(text="   \n\t", metadata={"source": "empty.txt"}),
        Document(text="real text", metadata={"source": "real.txt"}),
    ]

    chunks = split_documents(documents, chunk_size=20, chunk_overlap=5)

    assert len(chunks) == 1
    assert chunks[0].text == "real text"
    assert chunks[0].metadata["source"] == "real.txt"


@pytest.mark.parametrize(
    ("chunk_size", "chunk_overlap"),
    [
        (0, 0),
        (10, -1),
        (10, 10),
        (10, 11),
    ],
)
def test_split_documents_rejects_invalid_chunk_settings(chunk_size, chunk_overlap):
    documents = [Document(text="abc", metadata={"source": "x.txt"})]

    with pytest.raises(ValueError, match="chunk_size and chunk_overlap"):
        split_documents(documents, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
