from rag_app.qa import AnswerResult, answer_question
from rag_app.types import RetrievedChunk


class FakeRetriever:
    def __init__(self, chunks):
        self.chunks = chunks
        self.questions = []

    def retrieve(self, question: str):
        self.questions.append(question)
        return self.chunks


class FakeChatModel:
    def __init__(self):
        self.prompts = []

    def generate(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return "这是一个基于资料的回答。"


def test_answer_question_retrieves_builds_prompt_and_returns_sources(tmp_path):
    prompt_file = tmp_path / "prompt.md"
    prompt_file.write_text("Context:\n{context}\nQuestion:\n{question}", encoding="utf-8")
    chunks = [
        RetrievedChunk(
            text="RAG uses retrieved chunks.",
            metadata={"source": "rag.md", "page": None, "chunk_index": 0},
            score=0.1,
        )
    ]
    retriever = FakeRetriever(chunks)
    chat_model = FakeChatModel()

    result = answer_question(
        question="What does RAG use?",
        retriever=retriever,
        chat_model=chat_model,
        prompt_path=prompt_file,
    )

    assert result == AnswerResult(
        question="What does RAG use?",
        answer="这是一个基于资料的回答。",
        sources=[{"source": "rag.md", "page": None}],
        retrieved_chunks=chunks,
        prompt=chat_model.prompts[0],
    )
    assert retriever.questions == ["What does RAG use?"]
    assert "RAG uses retrieved chunks." in chat_model.prompts[0]
    assert "What does RAG use?" in chat_model.prompts[0]


def test_answer_question_rejects_blank_question(tmp_path):
    prompt_file = tmp_path / "prompt.md"
    prompt_file.write_text("{context}\n{question}", encoding="utf-8")

    try:
        answer_question(
            question=" ",
            retriever=FakeRetriever([]),
            chat_model=FakeChatModel(),
            prompt_path=prompt_file,
        )
    except ValueError as exc:
        assert "question" in str(exc)
    else:
        raise AssertionError("blank question should be rejected")
