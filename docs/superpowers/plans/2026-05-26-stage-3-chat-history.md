# Stage 3 Chat History Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add local JSONL chat history, recent history display, and PASS/PARTIAL/FAIL evaluation marks to RAGScope.

**Architecture:** Keep the Stage 2 Web RAG layers intact. Add a focused `history.py` JSONL store, extend Web schemas and service orchestration, expose history endpoints from FastAPI, and add a simple bottom history section to the existing single-page UI.

**Tech Stack:** Python, FastAPI, Pydantic, JSONL, pytest, plain HTML/CSS/JavaScript.

---

## 文件结构

- 修改 `src/rag_app/web/schemas.py`
  - 增加历史记录、历史列表、evaluation 更新请求等 schema。
  - 给 `ChatResponse` 增加 `record_id`。
- 新建 `src/rag_app/web/history.py`
  - 负责 JSONL 读写、追加记录、读取最近记录、更新 evaluation。
- 修改 `src/rag_app/web/services.py`
  - 注入 history store。
  - `/api/chat` 成功后保存记录。
  - 增加读取历史和更新标记的方法。
- 修改 `src/rag_app/web/app.py`
  - 增加 `GET /api/history`。
  - 增加 `PATCH /api/history/{record_id}`。
- 修改 `src/rag_app/web/static/index.html`
  - 增加历史记录区。
- 修改 `src/rag_app/web/static/styles.css`
  - 增加历史记录区样式。
- 修改 `src/rag_app/web/static/app.js`
  - 加载历史记录。
  - 渲染历史记录。
  - 支持展开详情。
  - 支持 PASS/PARTIAL/FAIL/Clear 标记。
- 新建 `tests/test_web_history.py`
  - 测试 JSONL history store。
- 修改 `tests/test_web_app.py`
  - 测试历史 API 和 `/api/chat` 的 `record_id`。
- 修改 `tests/test_web_services.py`
  - 测试 service 层保存和读取历史。
- 新建或修改 `docs/learning/stage-3-chat-history.zh.md`
  - 记录 Stage 3 学习总结和手动验证步骤。

## 默认约定

- 历史文件路径：`data/examples/chat_history.jsonl`
- 最近历史数量：20
- evaluation 合法值：`PASS`、`PARTIAL`、`FAIL`、`None`
- 历史列表排序：最新记录在最前
- 更新 evaluation：读取有效记录，更新目标记录，重写整个 JSONL
- 坏 JSONL 行：跳过，不让历史列表整体失败

## 任务 1：增加历史记录 Schema

**为什么做：** 前端、API、Service、History Store 必须对“历史记录长什么样”有统一约定。没有 schema，字段会散得像没收拾的抽屉。

**你学到什么：** API 数据结构是前后端和存储之间的合同。

**文件：**
- 修改：`src/rag_app/web/schemas.py`
- 修改：`tests/test_web_app.py`

- [ ] **步骤 1：先写失败测试**

修改 `tests/test_web_app.py` 中的 `FakeService.chat`，让它返回 `record_id`：

```python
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
```

在 `test_chat_endpoint_returns_learning_debug_fields` 中增加断言：

```python
    assert body["record_id"] == "record-1"
```

- [ ] **步骤 2：运行测试确认失败**

运行：

```powershell
python -m pytest tests\test_web_app.py::test_chat_endpoint_returns_learning_debug_fields -v
```

预期：失败，因为 `ChatResponse` 还没有 `record_id` 字段。

- [ ] **步骤 3：扩展 schema**

修改 `src/rag_app/web/schemas.py`：

```python
from pydantic import BaseModel, Field


EVALUATION_VALUES = {"PASS", "PARTIAL", "FAIL"}


class UploadResponse(BaseModel):
    file_name: str
    saved_path: str
    status: str = "uploaded"


class IngestResponse(BaseModel):
    document_count: int
    chunk_count: int
    chunk_size: int
    chunk_overlap: int
    embedding_mode: str
    chroma_dir: str


class ChatRequest(BaseModel):
    question: str = Field(min_length=1)
    top_k: int | None = Field(default=None, gt=0)


class SourceResponse(BaseModel):
    source: str | None
    page: object | None = None


class RetrievedChunkResponse(BaseModel):
    rank: int
    text: str
    source: str | None
    page: object | None = None
    chunk_index: object | None = None
    score: float
    rerank_score: float | None = None


class ChatResponse(BaseModel):
    record_id: str | None = None
    answer: str
    sources: list[SourceResponse]
    original_query: str
    rewritten_query: str
    retrieved: list[RetrievedChunkResponse]


class HistoryRecord(BaseModel):
    id: str
    created_at: str
    question: str
    answer: str
    sources: list[SourceResponse]
    original_query: str
    rewritten_query: str
    retrieved: list[RetrievedChunkResponse]
    evaluation: str | None = None


class HistoryResponse(BaseModel):
    records: list[HistoryRecord]


class EvaluationUpdateRequest(BaseModel):
    evaluation: str | None = None
```

- [ ] **步骤 4：运行目标测试**

运行：

```powershell
python -m pytest tests\test_web_app.py::test_chat_endpoint_returns_learning_debug_fields -v
```

预期：通过。

- [ ] **步骤 5：提交**

运行：

```powershell
git add src\rag_app\web\schemas.py tests\test_web_app.py
git commit -m "Add chat history schemas"
```

## 任务 2：增加 JSONL History Store

**为什么做：** 问答记录必须有一个独立存储模块。不要把文件读写塞进 `services.py`，否则 service 会变成大杂烩。

**你学到什么：** JSONL 是一行一条 JSON，适合追加式日志和小规模学习数据。

**文件：**
- 新建：`src/rag_app/web/history.py`
- 新建：`tests/test_web_history.py`

- [ ] **步骤 1：写失败测试**

创建 `tests/test_web_history.py`：

```python
import json

import pytest

from rag_app.web.history import (
    EvaluationValueError,
    HistoryNotFoundError,
    JsonlHistoryStore,
)
from rag_app.web.schemas import HistoryRecord


def make_record(record_id: str, question: str = "Q") -> HistoryRecord:
    return HistoryRecord(
        id=record_id,
        created_at=f"2026-05-26T10:00:0{record_id[-1]}+08:00",
        question=question,
        answer="A [1]",
        sources=[{"source": "data/raw/plan.docx", "page": None}],
        original_query=question,
        rewritten_query=question,
        retrieved=[
            {
                "rank": 1,
                "text": "evidence",
                "source": "data/raw/plan.docx",
                "page": None,
                "chunk_index": 1,
                "score": 0.1,
                "rerank_score": 0.2,
            }
        ],
        evaluation=None,
    )


def test_read_recent_returns_empty_when_file_missing(tmp_path):
    store = JsonlHistoryStore(tmp_path / "chat_history.jsonl")

    assert store.read_recent() == []


def test_append_then_read_recent_returns_newest_first(tmp_path):
    store = JsonlHistoryStore(tmp_path / "chat_history.jsonl")
    first = make_record("record-1", "first")
    second = make_record("record-2", "second")

    store.append(first)
    store.append(second)

    records = store.read_recent(limit=20)

    assert [record.id for record in records] == ["record-2", "record-1"]


def test_read_recent_respects_limit(tmp_path):
    store = JsonlHistoryStore(tmp_path / "chat_history.jsonl")
    store.append(make_record("record-1"))
    store.append(make_record("record-2"))
    store.append(make_record("record-3"))

    records = store.read_recent(limit=2)

    assert [record.id for record in records] == ["record-3", "record-2"]


def test_update_evaluation_rewrites_matching_record(tmp_path):
    store = JsonlHistoryStore(tmp_path / "chat_history.jsonl")
    store.append(make_record("record-1"))
    store.append(make_record("record-2"))

    updated = store.update_evaluation("record-1", "PASS")

    assert updated.id == "record-1"
    assert updated.evaluation == "PASS"
    records = {record.id: record for record in store.read_recent(limit=20)}
    assert records["record-1"].evaluation == "PASS"
    assert records["record-2"].evaluation is None


def test_update_evaluation_can_clear_mark(tmp_path):
    store = JsonlHistoryStore(tmp_path / "chat_history.jsonl")
    record = make_record("record-1")
    record.evaluation = "FAIL"
    store.append(record)

    updated = store.update_evaluation("record-1", None)

    assert updated.evaluation is None


def test_update_unknown_record_raises_not_found(tmp_path):
    store = JsonlHistoryStore(tmp_path / "chat_history.jsonl")
    store.append(make_record("record-1"))

    with pytest.raises(HistoryNotFoundError):
        store.update_evaluation("missing", "PASS")


def test_invalid_evaluation_is_rejected(tmp_path):
    store = JsonlHistoryStore(tmp_path / "chat_history.jsonl")
    store.append(make_record("record-1"))

    with pytest.raises(EvaluationValueError):
        store.update_evaluation("record-1", "GOOD")


def test_malformed_jsonl_lines_are_skipped(tmp_path):
    path = tmp_path / "chat_history.jsonl"
    valid = make_record("record-1").model_dump()
    path.write_text("not json\n" + json.dumps(valid, ensure_ascii=False) + "\n", encoding="utf-8")
    store = JsonlHistoryStore(path)

    records = store.read_recent()

    assert [record.id for record in records] == ["record-1"]
```

- [ ] **步骤 2：运行测试确认失败**

运行：

```powershell
python -m pytest tests\test_web_history.py -v
```

预期：失败，因为 `rag_app.web.history` 还不存在。

- [ ] **步骤 3：实现 History Store**

创建 `src/rag_app/web/history.py`：

```python
import json
from pathlib import Path

from rag_app.web.schemas import EVALUATION_VALUES, HistoryRecord


class HistoryNotFoundError(LookupError):
    pass


class EvaluationValueError(ValueError):
    pass


class JsonlHistoryStore:
    def __init__(self, path: str | Path = "data/examples/chat_history.jsonl"):
        self.path = Path(path)

    def append(self, record: HistoryRecord) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as file:
            file.write(record.model_dump_json() + "\n")

    def read_recent(self, *, limit: int = 20) -> list[HistoryRecord]:
        if limit <= 0:
            raise ValueError("limit must be greater than 0.")
        records = self._read_all()
        return list(reversed(records))[:limit]

    def update_evaluation(
        self,
        record_id: str,
        evaluation: str | None,
    ) -> HistoryRecord:
        self._validate_evaluation(evaluation)
        records = self._read_all()
        updated_record: HistoryRecord | None = None
        for index, record in enumerate(records):
            if record.id == record_id:
                updated_record = record.model_copy(update={"evaluation": evaluation})
                records[index] = updated_record
                break
        if updated_record is None:
            raise HistoryNotFoundError(f"History record not found: {record_id}")

        self._write_all(records)
        return updated_record

    def _read_all(self) -> list[HistoryRecord]:
        if not self.path.exists():
            return []

        records: list[HistoryRecord] = []
        with self.path.open("r", encoding="utf-8") as file:
            for line in file:
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(HistoryRecord.model_validate_json(line))
                except (ValueError, json.JSONDecodeError):
                    continue
        return records

    def _write_all(self, records: list[HistoryRecord]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as file:
            for record in records:
                file.write(record.model_dump_json() + "\n")

    def _validate_evaluation(self, evaluation: str | None) -> None:
        if evaluation is not None and evaluation not in EVALUATION_VALUES:
            raise EvaluationValueError(f"Invalid evaluation: {evaluation}")
```

- [ ] **步骤 4：运行 History Store 测试**

运行：

```powershell
python -m pytest tests\test_web_history.py -v
```

预期：全部通过。

- [ ] **步骤 5：提交**

运行：

```powershell
git add src\rag_app\web\history.py tests\test_web_history.py
git commit -m "Add JSONL chat history store"
```

## 任务 3：Service 层接入历史记录

**为什么做：** `/api/chat` 生成答案后，要由 service 把这次问答保存为历史记录。API 层不应该直接知道 JSONL 怎么写。

**你学到什么：** Service 层负责组织业务流程，History Store 负责持久化细节。

**文件：**
- 修改：`src/rag_app/web/services.py`
- 修改：`tests/test_web_services.py`

- [ ] **步骤 1：写失败测试**

在 `tests/test_web_services.py` 追加：

```python
from rag_app.web.schemas import ChatResponse, HistoryRecord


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


class FakeRetrieverForHistory:
    def __init__(self, *args, **kwargs):
        pass


class FakeChatModelForHistory:
    def __init__(self, *args, **kwargs):
        pass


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
    monkeypatch.setattr("rag_app.web.services.OpenAICompatibleChatModel", lambda **kwargs: object())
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
```

- [ ] **步骤 2：运行测试确认失败**

运行：

```powershell
python -m pytest tests\test_web_services.py::test_chat_saves_history_record tests\test_web_services.py::test_history_methods_delegate_to_store -v
```

预期：失败，因为 `WebRagService` 还不支持 `history_store`、`history` 和 `update_history_evaluation`。

- [ ] **步骤 3：实现 service 接入**

修改 `src/rag_app/web/services.py`：

```python
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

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
```

在 `WebRagService.__init__` 参数里加入：

```python
        history_store: JsonlHistoryStore | None = None,
```

在 `__init__` 内加入：

```python
        self.history_store = history_store or JsonlHistoryStore()
```

在 `chat` 返回前，创建并保存记录：

```python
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
```

在 `WebRagService` 中增加：

```python
    def history(self, *, limit: int = 20) -> HistoryResponse:
        return HistoryResponse(records=self.history_store.read_recent(limit=limit))

    def update_history_evaluation(
        self,
        record_id: str,
        evaluation: str | None,
    ) -> HistoryRecord:
        return self.history_store.update_evaluation(record_id, evaluation)
```

在文件底部增加：

```python
def _now_iso() -> str:
    return datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")


def _new_record_id() -> str:
    return f"{datetime.now(ZoneInfo('Asia/Shanghai')).strftime('%Y%m%d-%H%M%S')}-{uuid4().hex[:8]}"
```

- [ ] **步骤 4：运行 service 测试**

运行：

```powershell
python -m pytest tests\test_web_services.py -v
```

预期：全部通过。

- [ ] **步骤 5：提交**

运行：

```powershell
git add src\rag_app\web\services.py tests\test_web_services.py
git commit -m "Save chat responses to history"
```

## 任务 4：增加 History API

**为什么做：** 前端需要通过 API 读取历史和更新标记。不能让页面直接读文件，那是后端职责。

**你学到什么：** Web 页面通过 API 访问数据，文件系统细节留在后端。

**文件：**
- 修改：`src/rag_app/web/app.py`
- 修改：`tests/test_web_app.py`

- [ ] **步骤 1：写失败测试**

在 `tests/test_web_app.py` 的 `FakeService` 中增加：

```python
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
```

增加：

```python
class MissingHistoryService(FakeService):
    def update_history_evaluation(self, record_id: str, evaluation: str | None):
        from rag_app.web.history import HistoryNotFoundError

        raise HistoryNotFoundError(record_id)
```

新增测试：

```python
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
```

- [ ] **步骤 2：运行测试确认失败**

运行：

```powershell
python -m pytest tests\test_web_app.py -v
```

预期：失败，因为 API endpoints 还不存在。

- [ ] **步骤 3：实现 API**

修改 `src/rag_app/web/app.py` imports：

```python
from rag_app.web.history import EvaluationValueError, HistoryNotFoundError
from rag_app.web.schemas import (
    ChatRequest,
    ChatResponse,
    EvaluationUpdateRequest,
    HistoryRecord,
    HistoryResponse,
    IngestResponse,
    UploadResponse,
)
```

在 `create_app` 内加入：

```python
    @app.get("/api/history", response_model=HistoryResponse)
    def history(rag_service: WebRagService = Depends(get_service)):
        return rag_service.history(limit=20)

    @app.patch("/api/history/{record_id}", response_model=HistoryRecord)
    def update_history(
        record_id: str,
        request: EvaluationUpdateRequest,
        rag_service: WebRagService = Depends(get_service),
    ):
        try:
            return rag_service.update_history_evaluation(record_id, request.evaluation)
        except HistoryNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except EvaluationValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
```

- [ ] **步骤 4：运行 API 测试**

运行：

```powershell
python -m pytest tests\test_web_app.py -v
```

预期：全部通过。

- [ ] **步骤 5：提交**

运行：

```powershell
git add src\rag_app\web\app.py tests\test_web_app.py
git commit -m "Add chat history API"
```

## 任务 5：增加前端历史记录区

**为什么做：** 历史记录如果只存在 API 里，用户看不到，也就没有学习复盘价值。页面需要展示最近记录和标记按钮。

**你学到什么：** 持久化数据要通过 UI 回到用户的学习流程里，才有意义。

**文件：**
- 修改：`src/rag_app/web/static/index.html`
- 修改：`src/rag_app/web/static/styles.css`
- 修改：`src/rag_app/web/static/app.js`

- [ ] **步骤 1：修改 HTML**

在 `教学调试区` 后增加：

```html
      <section class="panel">
        <div class="section-heading">
          <h2>历史记录区</h2>
          <button id="refreshHistoryButton" type="button">刷新历史</button>
        </div>
        <div id="historyList" class="history-list">还没有历史记录。</div>
      </section>
```

- [ ] **步骤 2：修改 CSS**

追加：

```css
.section-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.history-list {
  display: grid;
  gap: 12px;
}

.history-item {
  border: 1px solid var(--line);
  border-radius: 6px;
  background: #fbfcfe;
  padding: 12px;
}

.history-summary {
  display: grid;
  grid-template-columns: 160px 1fr auto;
  gap: 12px;
  align-items: center;
  cursor: pointer;
}

.history-question {
  font-weight: 600;
}

.evaluation-pill {
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 4px 8px;
  color: var(--muted);
  background: #ffffff;
}

.history-detail {
  margin-top: 12px;
  display: none;
}

.history-item.open .history-detail {
  display: block;
}

.evaluation-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin: 10px 0;
}

@media (max-width: 820px) {
  .history-summary {
    grid-template-columns: 1fr;
  }
}
```

- [ ] **步骤 3：修改 JavaScript**

在顶部增加元素：

```javascript
const refreshHistoryButton = document.querySelector("#refreshHistoryButton");
const historyList = document.querySelector("#historyList");
```

在 `renderAnswer(data);` 后增加：

```javascript
    await loadHistory();
```

追加函数：

```javascript
refreshHistoryButton.addEventListener("click", loadHistory);

async function loadHistory() {
  try {
    const data = await requestJson("/api/history");
    renderHistory(data.records);
  } catch (error) {
    historyList.textContent = error.message;
  }
}

function renderHistory(records) {
  if (!records.length) {
    historyList.textContent = "还没有历史记录。";
    return;
  }

  historyList.innerHTML = "";
  for (const record of records) {
    const item = document.createElement("article");
    item.className = "history-item";
    item.innerHTML = `
      <div class="history-summary">
        <span>${escapeHtml(record.created_at)}</span>
        <span class="history-question">${escapeHtml(record.question)}</span>
        <span class="evaluation-pill">${record.evaluation || "未标记"}</span>
      </div>
      <div class="history-detail">
        <div class="evaluation-actions">
          <button data-evaluation="PASS">PASS</button>
          <button data-evaluation="PARTIAL">PARTIAL</button>
          <button data-evaluation="FAIL">FAIL</button>
          <button data-evaluation="">Clear</button>
        </div>
        <h3>答案</h3>
        <pre>${escapeHtml(record.answer)}</pre>
        <h3>来源</h3>
        <ul>${record.sources.map((source) => `<li>${escapeHtml(source.source || "unknown")} page=${source.page ?? "None"}</li>`).join("")}</ul>
        <h3>原始问题</h3>
        <pre>${escapeHtml(record.original_query)}</pre>
        <h3>改写后的问题</h3>
        <pre>${escapeHtml(record.rewritten_query)}</pre>
        <h3>Retrieved chunks</h3>
        <div>${record.retrieved.map(renderHistoryChunk).join("")}</div>
      </div>
    `;

    item.querySelector(".history-summary").addEventListener("click", () => {
      item.classList.toggle("open");
    });
    for (const button of item.querySelectorAll("[data-evaluation]")) {
      button.addEventListener("click", async (event) => {
        event.stopPropagation();
        const value = button.dataset.evaluation || null;
        await updateEvaluation(record.id, value);
      });
    }
    historyList.appendChild(item);
  }
}

function renderHistoryChunk(chunk) {
  const rerank = chunk.rerank_score === null ? "无" : chunk.rerank_score.toFixed(4);
  return `
    <article class="chunk-card">
      <div class="chunk-meta">
        #${chunk.rank} score=${chunk.score.toFixed(4)}
        rerank=${rerank} source=${escapeHtml(chunk.source || "unknown")}
        chunk=${chunk.chunk_index ?? "None"}
      </div>
      <pre>${escapeHtml(chunk.text)}</pre>
    </article>
  `;
}

async function updateEvaluation(recordId, evaluation) {
  await requestJson(`/api/history/${recordId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ evaluation }),
  });
  await loadHistory();
}
```

在文件末尾 `checkHealth();` 后增加：

```javascript
loadHistory();
```

- [ ] **步骤 4：运行 API 测试**

运行：

```powershell
python -m pytest tests\test_web_app.py -v
```

预期：通过。

- [ ] **步骤 5：提交**

运行：

```powershell
git add src\rag_app\web\static\index.html src\rag_app\web\static\styles.css src\rag_app\web\static\app.js
git commit -m "Add chat history UI"
```

## 任务 6：Stage 3 学习文档和手动验证

**为什么做：** 新功能做完后，要让用户知道怎么验证、怎么学习、看什么结果。否则功能会变成“能用但不会复盘”。

**你学到什么：** 持久化功能的核心验证是刷新后数据还在。

**文件：**
- 新建：`docs/learning/stage-3-chat-history.zh.md`

- [ ] **步骤 1：创建学习文档**

创建 `docs/learning/stage-3-chat-history.zh.md`：

```markdown
# Stage 3 对话历史与评估标记学习总结

日期：2026-05-26

## 1. Stage 3 做了什么

Stage 3 给 RAGScope 增加了对话历史和人工评估标记。

现在每次提问后，系统会把问题、答案、来源、retrieved chunks、score、rerank score 保存到本地 JSONL 文件。

## 2. 为什么要保存历史

只看一次答案，学习价值很低。

保存历史以后，可以复盘：

- 哪些问题答得好。
- 哪些问题检索错了。
- 哪些问题答案过度发挥。
- 哪些 retrieved chunks 真正支持答案。

## 3. JSONL 是什么

JSONL 是一行一条 JSON。

在本项目里：

```text
data/examples/chat_history.jsonl
```

一行就是一次问答记录。

## 4. PASS / PARTIAL / FAIL 是什么

- PASS：答案正确，证据正确。
- PARTIAL：答案部分正确，或证据命中但回答不完整。
- FAIL：答案错误，或没有找到正确证据。

## 5. 手动验证步骤

1. 启动 Web 应用。
2. 提问一个问题。
3. 查看历史记录区是否出现新记录。
4. 展开记录，检查答案、来源和 retrieved chunks。
5. 标记 PASS。
6. 刷新页面。
7. 确认记录和 PASS 标记仍然存在。

## 6. 学习重点

Stage 3 的重点不是“像聊天软件”，而是把问答变成可复盘的数据。

没有历史记录，就没有稳定改进 RAG 的基础。
```

- [ ] **步骤 2：运行全量测试**

运行：

```powershell
python -m pytest
```

预期：全部通过。

- [ ] **步骤 3：手动验证**

运行：

```powershell
python scripts\serve_web.py
```

打开：

```text
http://127.0.0.1:8000
```

验证：

```text
提问 -> 历史出现记录 -> 展开有证据 -> 标记 PASS -> 刷新后 PASS 仍在
```

- [ ] **步骤 4：提交**

运行：

```powershell
git add docs\learning\stage-3-chat-history.zh.md
git commit -m "Add Stage 3 chat history learning notes"
```

## 自检记录

- 设计覆盖：保存历史、返回 record_id、读取历史、页面展示、展开详情、评估标记、JSONL 重写、错误处理和测试都已映射到任务。
- 范围控制：没有加入 SQLite、搜索、筛选、分页、备注、导出、统计图和多知识库。
- 类型一致：`HistoryRecord`、`HistoryResponse`、`EvaluationUpdateRequest`、`record_id` 在 schema、service、API 和前端中保持一致。
- 学习目标：每个任务都围绕“把问答变成可复盘数据”展开。
