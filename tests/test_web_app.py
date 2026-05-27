from fastapi.testclient import TestClient

from rag_app.web.app import create_app
from rag_app.web.schemas import ChatResponse, IngestResponse, UploadResponse


class FakeService:
    async def save_upload(self, upload):
        return UploadResponse(
            file_name=upload.filename,
            saved_path=f"data/raw/{upload.filename}",
        )

    def ingest(self):
        return IngestResponse(
            document_count=1,
            chunk_count=2,
            chunk_size=800,
            chunk_overlap=100,
            embedding_mode="real",
            chroma_dir="data/chroma",
        )

    def chat(self, *, question: str, top_k: int | None = None):
        return ChatResponse(
            record_id="record-1",
            answer="第8周的主作品集项目是智能客服知识库助手 [1]。",
            sources=[{"source": "data/raw/plan.docx", "page": None}],
            original_query=question,
            rewritten_query=question,
            retrieved=[
                {
                    "rank": 1,
                    "text": "第8周的主作品集项目是智能客服知识库助手。",
                    "source": "data/raw/plan.docx",
                    "page": None,
                    "chunk_index": 14,
                    "score": 0.28,
                    "rerank_score": 0.58,
                }
            ],
        )

    def history(self, *, limit: int = 20):
        from rag_app.web.schemas import HistoryRecord, HistoryResponse

        return HistoryResponse(
            records=[
                HistoryRecord(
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
            ]
        )

    def update_history_evaluation(self, record_id: str, evaluation: str | None):
        from rag_app.web.schemas import HistoryRecord

        return HistoryRecord(
            id=record_id,
            created_at="2026-05-26T10:00:00+08:00",
            question="Q",
            answer="A [1]",
            sources=[{"source": "plan.docx", "page": None}],
            original_query="Q",
            rewritten_query="Q",
            retrieved=[],
            evaluation=evaluation,
        )


class ErrorService(FakeService):
    def ingest(self):
        raise ValueError("请先上传文档，再重建知识库。")


class RuntimeErrorService(FakeService):
    def chat(self, *, question: str, top_k: int | None = None):
        raise RuntimeError("provider timeout")


class MissingHistoryService(FakeService):
    def update_history_evaluation(self, record_id: str, evaluation: str | None):
        from rag_app.web.history import HistoryNotFoundError

        raise HistoryNotFoundError(record_id)


def test_health_endpoint():
    client = TestClient(create_app(service=FakeService()))

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_upload_endpoint_returns_saved_file():
    client = TestClient(create_app(service=FakeService()))

    response = client.post(
        "/api/documents/upload",
        files={"file": ("notes.md", b"# Notes", "text/markdown")},
    )

    assert response.status_code == 200
    assert response.json()["file_name"] == "notes.md"


def test_ingest_endpoint_returns_summary():
    client = TestClient(create_app(service=FakeService()))

    response = client.post("/api/ingest")

    assert response.status_code == 200
    assert response.json()["document_count"] == 1
    assert response.json()["chunk_count"] == 2


def test_chat_endpoint_returns_learning_debug_fields():
    client = TestClient(create_app(service=FakeService()))

    response = client.post(
        "/api/chat",
        json={"question": "第8周的主作品集项目是什么？", "top_k": 8},
    )

    body = response.json()
    assert response.status_code == 200
    assert body["answer"].startswith("第8周")
    assert body["original_query"] == "第8周的主作品集项目是什么？"
    assert body["rewritten_query"] == "第8周的主作品集项目是什么？"
    assert body["retrieved"][0]["rerank_score"] == 0.58
    assert body["record_id"] == "record-1"


def test_value_error_becomes_chinese_400_response():
    client = TestClient(create_app(service=ErrorService()))

    response = client.post("/api/ingest")

    assert response.status_code == 400
    assert response.json() == {"detail": "请先上传文档，再重建知识库。"}


def test_runtime_error_becomes_readable_chinese_502_response():
    client = TestClient(create_app(service=RuntimeErrorService()))

    response = client.post("/api/chat", json={"question": "Q", "top_k": 8})

    assert response.status_code == 502
    assert response.json() == {"detail": "大模型 API 调用失败：provider timeout"}


def test_history_endpoint_returns_records():
    client = TestClient(create_app(service=FakeService()))

    response = client.get("/api/history")

    assert response.status_code == 200
    assert response.json()["records"][0]["id"] == "record-1"


def test_patch_history_updates_evaluation():
    client = TestClient(create_app(service=FakeService()))

    response = client.patch("/api/history/record-1", json={"evaluation": "PASS"})

    assert response.status_code == 200
    assert response.json()["evaluation"] == "PASS"


def test_patch_history_can_clear_evaluation():
    client = TestClient(create_app(service=FakeService()))

    response = client.patch("/api/history/record-1", json={"evaluation": None})

    assert response.status_code == 200
    assert response.json()["evaluation"] is None


def test_patch_history_unknown_id_returns_404():
    client = TestClient(create_app(service=MissingHistoryService()))

    response = client.patch("/api/history/missing", json={"evaluation": "PASS"})

    assert response.status_code == 404
