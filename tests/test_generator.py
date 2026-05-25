from pathlib import Path

from rag_app.generator import assemble_context, assemble_prompt, extract_sources
from rag_app.types import RetrievedChunk


def test_assemble_context_formats_chunks_with_sources():
    chunks = [
        RetrievedChunk(
            text="RAG retrieves chunks before answering.",
            metadata={"source": "rag.md", "page": None, "chunk_index": 0},
            score=0.12,
        ),
        RetrievedChunk(
            text="Embedding turns text into vectors.",
            metadata={"source": "embedding.pdf", "page": 3, "chunk_index": 2},
            score=0.34,
        ),
    ]

    context = assemble_context(chunks)

    assert "[1] source=rag.md page=None chunk=0 score=0.1200" in context
    assert "RAG retrieves chunks before answering." in context
    assert "[2] source=embedding.pdf page=3 chunk=2 score=0.3400" in context
    assert "Embedding turns text into vectors." in context


def test_assemble_context_labels_sources_for_bracket_citations():
    chunks = [
        RetrievedChunk(
            text="RAG retrieves evidence.",
            metadata={"source": "rag.md", "page": None, "chunk_index": 0},
            score=0.12,
        )
    ]

    context = assemble_context(chunks)

    assert context.startswith("[1] ")


def test_assemble_context_marks_empty_retrieval():
    assert assemble_context([]) == "No retrieved context."


def test_assemble_prompt_fills_template_context_and_question(tmp_path):
    template = tmp_path / "rag_qa.md"
    template.write_text("Context:\n{context}\nQuestion:\n{question}", encoding="utf-8")
    chunks = [
        RetrievedChunk(
            text="A retriever finds useful chunks.",
            metadata={"source": "notes.md", "page": None, "chunk_index": 1},
            score=0.2,
        )
    ]

    prompt = assemble_prompt(
        question="What does a retriever do?",
        chunks=chunks,
        prompt_path=template,
    )

    assert "A retriever finds useful chunks." in prompt
    assert "What does a retriever do?" in prompt
    assert "{context}" not in prompt
    assert "{question}" not in prompt


def test_default_prompt_requires_bracket_citations():
    prompt = assemble_prompt(
        question="What is RAG?",
        chunks=[
            RetrievedChunk(
                text="RAG retrieves evidence before answering.",
                metadata={"source": "rag.md", "page": None, "chunk_index": 0},
                score=0.1,
            )
        ],
    )

    assert "Use citations like [1]" in prompt


def test_default_prompt_limits_unsolicited_advice_for_fact_questions():
    prompt = assemble_prompt(
        question="推荐的职业路线有哪些？",
        chunks=[
            RetrievedChunk(
                text="推荐职业路线包括AIGC应用工程师、AI训练师和AI产品运营。",
                metadata={"source": "plan.docx", "page": None, "chunk_index": 29},
                score=0.1,
            )
        ],
    )

    assert "Do not add recommendations" in prompt
    assert "unless the user explicitly asks" in prompt


def test_extract_sources_deduplicates_sources_in_order():
    chunks = [
        RetrievedChunk(text="one", metadata={"source": "a.md", "page": None}, score=0.1),
        RetrievedChunk(text="two", metadata={"source": "a.md", "page": None}, score=0.2),
        RetrievedChunk(text="three", metadata={"source": "b.pdf", "page": 2}, score=0.3),
    ]

    assert extract_sources(chunks) == [
        {"source": "a.md", "page": None},
        {"source": "b.pdf", "page": 2},
    ]
