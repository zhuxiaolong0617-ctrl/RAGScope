# Stage 2 Web 学习工作台实现计划

> **给执行者的要求：** 实现本计划时必须使用 `superpowers:subagent-driven-development` 或 `superpowers:executing-plans`。每个步骤都使用复选框，方便逐步追踪。

**目标：** 做出一个本地 Web 学习工作台，支持上传文档、覆盖重建知识库、提问、查看答案、查看来源和检索证据。

**架构：** 现有 `rag_app` 继续作为 RAG 核心，不重写。新增 `rag_app.web` 作为 Web 层，负责 FastAPI 接口和静态页面。页面只调用后端接口，后端再复用 Stage 1 已验证过的 ingest、retrieve、rerank、rewrite、answer 能力。

**技术栈：** Python、FastAPI、Uvicorn、python-multipart、Chroma、现有 `rag_app` 模块、原生 HTML/CSS/JavaScript、pytest、FastAPI TestClient。

---

## 文件结构

- 修改 `requirements.txt`
  - 增加 Web 服务依赖。
- 新建 `src/rag_app/web/__init__.py`
  - 标记 Web 包。
- 新建 `src/rag_app/web/schemas.py`
  - 定义接口请求和响应结构。
- 新建 `src/rag_app/web/services.py`
  - 放 Web 业务逻辑：上传校验、入库、问答、检索结果序列化。
- 新建 `src/rag_app/web/app.py`
  - 创建 FastAPI 应用、接口、静态页面挂载、错误转换。
- 新建 `src/rag_app/web/static/index.html`
  - 单页学习工作台。
- 新建 `src/rag_app/web/static/styles.css`
  - 页面样式。
- 新建 `src/rag_app/web/static/app.js`
  - 浏览器交互逻辑。
- 新建 `scripts/serve_web.py`
  - 启动本地 Web 服务。
- 新建 `tests/test_web_services.py`
  - 测试服务层。
- 新建 `tests/test_web_app.py`
  - 测试 API。
- 修改 `README.md`
  - 增加 Stage 2 Web 使用说明。

## 默认参数

第一版 Web 工作台使用 Stage 1 验证过的稳定基线：

- collection name：`rag_chunks`
- embedding：`real`
- rerank：`keyword`
- rewrite：`rule`
- 上传目录：`data/raw`
- top_k 默认值：读取 `.env` 里的 `TOP_K`
- 入库模式：覆盖重建旧向量库

## 任务 1：增加 Web 依赖

**为什么做：** 现在项目只有命令行能力，没有 Web 服务能力。FastAPI 负责后端接口，Uvicorn 负责启动服务，python-multipart 负责接收上传文件。

**你学到什么：** Web RAG 不是把命令行复制到浏览器，而是先让浏览器能通过 HTTP 接口调用后端。

**文件：**
- 修改：`requirements.txt`

- [ ] **步骤 1：修改依赖文件**

在 `requirements.txt` 末尾加入：

```text
fastapi>=0.115.0
uvicorn>=0.30.0
python-multipart>=0.0.9
httpx>=0.27.0
```

- [ ] **步骤 2：安装依赖**

运行：

```powershell
pip install -r requirements.txt
```

预期：安装完成，没有报错。

- [ ] **步骤 3：跑现有测试**

运行：

```powershell
python -m pytest
```

预期：Stage 1 的现有测试全部通过。

- [ ] **步骤 4：提交**

运行：

```powershell
git add requirements.txt
git commit -m "Add web app dependencies"
```

## 任务 2：增加 Web 接口数据结构

**为什么做：** 前端和后端需要约定“传什么、返回什么”。没有结构定义，接口迟早变成口头协议，口头协议在代码里约等于没有协议。

**你学到什么：** API schema 就是前后端之间的合同。

**文件：**
- 新建：`src/rag_app/web/__init__.py`
- 新建：`src/rag_app/web/schemas.py`

- [ ] **步骤 1：创建 Web 包**

创建 `src/rag_app/web/__init__.py`：

```python
"""Web API and static UI for the RAG learning workbench."""
```

- [ ] **步骤 2：创建接口模型**

创建 `src/rag_app/web/schemas.py`：

```python
from pydantic import BaseModel, Field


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
    answer: str
    sources: list[SourceResponse]
    original_query: str
    rewritten_query: str
    retrieved: list[RetrievedChunkResponse]
```

- [ ] **步骤 3：验证能导入**

运行：

```powershell
$env:PYTHONPATH='src'; python -c "from rag_app.web.schemas import ChatRequest; print(ChatRequest(question='test'))"
```

预期：打印出 `ChatRequest` 对象。

- [ ] **步骤 4：提交**

```powershell
git add src/rag_app/web/__init__.py src/rag_app/web/schemas.py
git commit -m "Add web API schemas"
```

## 任务 3：增加 Web 服务层

**为什么做：** FastAPI 路由不应该直接塞满业务逻辑。上传、入库、问答这些动作放进 service，接口层只负责接请求和返回响应。

**你学到什么：** 后端常见分层：API 层负责 HTTP，service 层负责业务，RAG 模块负责核心能力。

**文件：**
- 新建：`src/rag_app/web/services.py`
- 新建：`tests/test_web_services.py`

- [ ] **步骤 1：先写失败测试**

创建 `tests/test_web_services.py`：

```python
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
```

- [ ] **步骤 2：确认测试失败**

运行：

```powershell
python -m pytest tests/test_web_services.py -v
```

预期：失败，因为 `rag_app.web.services` 还不存在。

- [ ] **步骤 3：实现服务层**

创建 `src/rag_app/web/services.py`。核心内容：

```python
from pathlib import Path
from typing import Any

from fastapi import UploadFile

from rag_app.config import AppConfig, load_config
from rag_app.ingest import ingest_path
from rag_app.llm import OpenAICompatibleChatModel
from rag_app.qa import answer_question
from rag_app.retriever import Retriever
from rag_app.runtime import create_embedding_model, create_query_rewriter, create_reranker
from rag_app.vectorstore import ChromaVectorStore
from rag_app.web.schemas import ChatResponse, IngestResponse, RetrievedChunkResponse, UploadResponse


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
    ):
        self.config = config or load_config()
        self.raw_dir = Path(raw_dir)
        self.chroma_dir = Path(chroma_dir) if chroma_dir is not None else self.config.chroma_dir
        self.collection_name = collection_name
        self.embedding_mode = embedding_mode
        self.rerank_mode = rerank_mode
        self.rewrite_mode = rewrite_mode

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
        rewritten_query = query_rewriter.rewrite(question) if query_rewriter is not None else question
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
        result = answer_question(question=question, retriever=retriever, chat_model=chat_model)

        return ChatResponse(
            answer=result.answer,
            sources=result.sources,
            original_query=question,
            rewritten_query=rewritten_query,
            retrieved=serialize_retrieved_chunks(result.retrieved_chunks),
        )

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
```

- [ ] **步骤 4：跑服务层测试**

```powershell
python -m pytest tests/test_web_services.py -v
```

预期：全部通过。

- [ ] **步骤 5：提交**

```powershell
git add src/rag_app/web/services.py tests/test_web_services.py
git commit -m "Add web RAG service layer"
```

## 任务 4：增加 FastAPI 接口

**为什么做：** 浏览器不能直接调用 Python 函数，它只能发 HTTP 请求。FastAPI 就是把 Python 能力包装成 HTTP 接口。

**你学到什么：** `/api/documents/upload`、`/api/ingest`、`/api/chat` 分别对应文档进入、知识库构建、问题回答。

**文件：**
- 新建：`src/rag_app/web/app.py`
- 新建：`tests/test_web_app.py`

- [ ] **步骤 1：先写 API 测试**

创建 `tests/test_web_app.py`：

```python
from fastapi.testclient import TestClient

from rag_app.web.app import create_app
from rag_app.web.schemas import ChatResponse, IngestResponse, UploadResponse


class FakeService:
    async def save_upload(self, upload):
        return UploadResponse(file_name=upload.filename, saved_path=f"data/raw/{upload.filename}")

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


class ErrorService(FakeService):
    def ingest(self):
        raise ValueError("请先上传文档，再重建知识库。")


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


def test_value_error_becomes_chinese_400_response():
    client = TestClient(create_app(service=ErrorService()))
    response = client.post("/api/ingest")
    assert response.status_code == 400
    assert response.json() == {"detail": "请先上传文档，再重建知识库。"}
```

- [ ] **步骤 2：确认测试失败**

```powershell
python -m pytest tests/test_web_app.py -v
```

预期：失败，因为 `rag_app.web.app` 还不存在。

- [ ] **步骤 3：实现 FastAPI 应用**

创建 `src/rag_app/web/app.py`：

```python
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from rag_app.web.schemas import ChatRequest, ChatResponse, IngestResponse, UploadResponse
from rag_app.web.services import WebRagService


STATIC_DIR = Path(__file__).parent / "static"


def create_app(service: WebRagService | None = None) -> FastAPI:
    app = FastAPI(title="RAG Learning Workbench")
    app.state.service = service or WebRagService()

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    def get_service() -> WebRagService:
        return app.state.service

    @app.get("/")
    def index():
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.post("/api/documents/upload", response_model=UploadResponse)
    async def upload_document(
        file: UploadFile = File(...),
        rag_service: WebRagService = Depends(get_service),
    ):
        try:
            return await rag_service.save_upload(file)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/ingest", response_model=IngestResponse)
    def ingest(rag_service: WebRagService = Depends(get_service)):
        try:
            return rag_service.ingest()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/chat", response_model=ChatResponse)
    def chat(request: ChatRequest, rag_service: WebRagService = Depends(get_service)):
        try:
            return rag_service.chat(question=request.question, top_k=request.top_k)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=502, detail=f"大模型 API 调用失败：{exc}") from exc

    return app


app = create_app()
```

- [ ] **步骤 4：跑 API 测试**

```powershell
python -m pytest tests/test_web_app.py -v
```

预期：全部通过。

- [ ] **步骤 5：跑全量测试**

```powershell
python -m pytest
```

预期：全部通过。

- [ ] **步骤 6：提交**

```powershell
git add src/rag_app/web/app.py tests/test_web_app.py
git commit -m "Add FastAPI web API"
```

## 任务 5：增加单页 Web UI

**为什么做：** API 已经能工作，但用户不能直接面对接口。页面负责把上传、入库、提问、证据查看组织成一个学习流程。

**你学到什么：** UI 是 RAG 流程的可视化入口，不只是一个聊天框。

**文件：**
- 新建：`src/rag_app/web/static/index.html`
- 新建：`src/rag_app/web/static/styles.css`
- 新建：`src/rag_app/web/static/app.js`

- [ ] **步骤 1：创建 HTML 页面**

创建 `src/rag_app/web/static/index.html`，页面必须包含：

```html
<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>RAG 学习工作台</title>
    <link rel="stylesheet" href="/static/styles.css" />
  </head>
  <body>
    <main class="app-shell">
      <header class="page-header">
        <div>
          <h1>RAG 学习工作台</h1>
          <p>上传文档，重建知识库，提问，并查看答案背后的检索证据。</p>
        </div>
        <span id="healthStatus" class="status-pill">检查服务中</span>
      </header>

      <section class="panel document-panel">
        <h2>文档区</h2>
        <p>上传 docx、pdf、txt 或 md 文件。重建知识库会覆盖旧向量库。</p>
        <div class="row">
          <input id="fileInput" type="file" accept=".docx,.pdf,.txt,.md" />
          <button id="uploadButton">上传文档</button>
          <button id="ingestButton">重建知识库</button>
        </div>
        <pre id="documentStatus" class="status-box">等待上传文档。</pre>
      </section>

      <section class="workspace-grid">
        <section class="panel">
          <h2>提问区</h2>
          <label for="questionInput">问题</label>
          <textarea id="questionInput" rows="5">第8周的主作品集项目是什么？</textarea>
          <label for="topKInput">top_k</label>
          <input id="topKInput" type="number" min="1" max="20" value="8" />
          <button id="askButton">发送问题</button>
        </section>

        <section class="panel">
          <h2>回答区</h2>
          <div id="answerBox" class="answer-box">还没有答案。</div>
          <h3>来源</h3>
          <ul id="sourcesList" class="sources-list"></ul>
        </section>
      </section>

      <section class="panel">
        <h2>教学调试区</h2>
        <div class="debug-grid">
          <div>
            <h3>原始问题</h3>
            <pre id="originalQuery">等待提问。</pre>
          </div>
          <div>
            <h3>改写后的问题</h3>
            <pre id="rewrittenQuery">等待提问。</pre>
          </div>
        </div>
        <div id="retrievedChunks" class="chunk-list"></div>
      </section>
    </main>
    <script src="/static/app.js"></script>
  </body>
</html>
```

- [ ] **步骤 2：创建 CSS**

创建 `src/rag_app/web/static/styles.css`。样式要求：

```css
:root {
  --bg: #f6f7f9;
  --panel: #ffffff;
  --text: #18202a;
  --muted: #5c6673;
  --line: #d9dee7;
  --accent: #2457c5;
  --accent-dark: #183f91;
  --danger: #b42318;
}

* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
}
button, input, textarea { font: inherit; }
button {
  border: 0;
  border-radius: 6px;
  background: var(--accent);
  color: #ffffff;
  cursor: pointer;
  padding: 10px 14px;
}
button:hover { background: var(--accent-dark); }
button:disabled { cursor: not-allowed; opacity: 0.55; }
input, textarea {
  width: 100%;
  border: 1px solid var(--line);
  border-radius: 6px;
  padding: 10px;
}
pre { white-space: pre-wrap; word-break: break-word; }
.app-shell {
  width: min(1180px, calc(100% - 32px));
  margin: 0 auto;
  padding: 24px 0 40px;
}
.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}
.page-header h1 { margin: 0 0 6px; font-size: 28px; }
.page-header p, .panel p { color: var(--muted); margin: 0; }
.panel {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 18px;
  margin-bottom: 16px;
}
.panel h2 { margin: 0 0 10px; font-size: 20px; }
.panel h3 { margin: 16px 0 8px; font-size: 15px; }
.row {
  display: grid;
  grid-template-columns: 1fr auto auto;
  gap: 10px;
  margin-top: 14px;
}
.workspace-grid {
  display: grid;
  grid-template-columns: 0.9fr 1.1fr;
  gap: 16px;
}
.status-pill {
  border: 1px solid var(--line);
  border-radius: 999px;
  background: #ffffff;
  color: var(--muted);
  padding: 8px 12px;
}
.status-box, .answer-box, .chunk-card, .debug-grid pre {
  border: 1px solid var(--line);
  border-radius: 6px;
  background: #fbfcfe;
  padding: 12px;
}
.answer-box { min-height: 140px; line-height: 1.7; }
.sources-list { padding-left: 20px; }
.debug-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}
.chunk-card { margin-top: 12px; }
.chunk-meta { color: var(--muted); font-size: 13px; margin-bottom: 8px; }
.error { color: var(--danger); }
@media (max-width: 820px) {
  .page-header, .workspace-grid, .debug-grid, .row {
    grid-template-columns: 1fr;
    display: grid;
  }
}
```

- [ ] **步骤 3：创建 JavaScript**

创建 `src/rag_app/web/static/app.js`，必须实现：

```javascript
const healthStatus = document.querySelector("#healthStatus");
const fileInput = document.querySelector("#fileInput");
const uploadButton = document.querySelector("#uploadButton");
const ingestButton = document.querySelector("#ingestButton");
const documentStatus = document.querySelector("#documentStatus");
const questionInput = document.querySelector("#questionInput");
const topKInput = document.querySelector("#topKInput");
const askButton = document.querySelector("#askButton");
const answerBox = document.querySelector("#answerBox");
const sourcesList = document.querySelector("#sourcesList");
const originalQuery = document.querySelector("#originalQuery");
const rewrittenQuery = document.querySelector("#rewrittenQuery");
const retrievedChunks = document.querySelector("#retrievedChunks");

async function requestJson(url, options = {}) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "请求失败。");
  return data;
}

async function checkHealth() {
  try {
    await requestJson("/api/health");
    healthStatus.textContent = "服务正常";
  } catch (error) {
    healthStatus.textContent = "服务异常";
    healthStatus.classList.add("error");
  }
}

uploadButton.addEventListener("click", async () => {
  const file = fileInput.files[0];
  if (!file) {
    documentStatus.textContent = "请先选择一个文档。";
    return;
  }
  const form = new FormData();
  form.append("file", file);
  uploadButton.disabled = true;
  documentStatus.textContent = "正在上传文档...";
  try {
    const data = await requestJson("/api/documents/upload", { method: "POST", body: form });
    documentStatus.textContent = `上传成功：${data.file_name}\n保存位置：${data.saved_path}`;
  } catch (error) {
    documentStatus.textContent = error.message;
  } finally {
    uploadButton.disabled = false;
  }
});

ingestButton.addEventListener("click", async () => {
  ingestButton.disabled = true;
  documentStatus.textContent = "正在重建知识库，这一步会调用 embedding API...";
  try {
    const data = await requestJson("/api/ingest", { method: "POST" });
    documentStatus.textContent = [
      "知识库重建完成。",
      `文档数量：${data.document_count}`,
      `chunk 数量：${data.chunk_count}`,
      `chunk_size：${data.chunk_size}`,
      `chunk_overlap：${data.chunk_overlap}`,
      `embedding：${data.embedding_mode}`,
      `Chroma：${data.chroma_dir}`,
    ].join("\n");
  } catch (error) {
    documentStatus.textContent = error.message;
  } finally {
    ingestButton.disabled = false;
  }
});

askButton.addEventListener("click", async () => {
  const question = questionInput.value.trim();
  const topK = Number(topKInput.value);
  if (!question) {
    answerBox.textContent = "问题不能为空。";
    return;
  }
  askButton.disabled = true;
  answerBox.textContent = "正在检索并生成答案...";
  sourcesList.innerHTML = "";
  retrievedChunks.innerHTML = "";
  try {
    const data = await requestJson("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, top_k: topK }),
    });
    renderAnswer(data);
  } catch (error) {
    answerBox.textContent = error.message;
  } finally {
    askButton.disabled = false;
  }
});

function renderAnswer(data) {
  answerBox.textContent = data.answer;
  originalQuery.textContent = data.original_query;
  rewrittenQuery.textContent = data.rewritten_query;
  sourcesList.innerHTML = "";
  for (const source of data.sources) {
    const item = document.createElement("li");
    item.textContent = `${source.source || "unknown"} page=${source.page ?? "None"}`;
    sourcesList.appendChild(item);
  }
  retrievedChunks.innerHTML = "";
  for (const chunk of data.retrieved) {
    const card = document.createElement("article");
    card.className = "chunk-card";
    const rerank = chunk.rerank_score === null ? "无" : chunk.rerank_score.toFixed(4);
    card.innerHTML = `
      <div class="chunk-meta">
        #${chunk.rank} score=${chunk.score.toFixed(4)}
        rerank=${rerank} source=${chunk.source || "unknown"}
        chunk=${chunk.chunk_index ?? "None"}
      </div>
      <pre>${escapeHtml(chunk.text)}</pre>
    `;
    retrievedChunks.appendChild(card);
  }
}

function escapeHtml(value) {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

checkHealth();
```

- [ ] **步骤 4：跑 API 测试**

```powershell
python -m pytest tests/test_web_app.py -v
```

预期：全部通过。

- [ ] **步骤 5：提交**

```powershell
git add src/rag_app/web/static/index.html src/rag_app/web/static/styles.css src/rag_app/web/static/app.js
git commit -m "Add web learning workbench UI"
```

## 任务 6：增加启动脚本和 README 说明

**为什么做：** 用户不应该记一长串 uvicorn 命令。脚本让启动方式稳定，README 让下次不靠记忆。

**你学到什么：** 项目落地不是代码能跑就完了，还要能被重复启动、重复验证。

**文件：**
- 新建：`scripts/serve_web.py`
- 修改：`README.md`

- [ ] **步骤 1：创建启动脚本**

创建 `scripts/serve_web.py`：

```python
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import uvicorn


def main() -> None:
    uvicorn.run(
        "rag_app.web.app:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
    )


if __name__ == "__main__":
    main()
```

- [ ] **步骤 2：更新 README**

在 `README.md` 增加：

````markdown
## Stage 2: Web 学习工作台

启动本地 Web 应用：

```powershell
python scripts\serve_web.py
```

打开浏览器：

```text
http://127.0.0.1:8000
```

推荐学习流程：

1. 上传 `.docx`、`.pdf`、`.txt` 或 `.md` 文档。
2. 点击“重建知识库”。
3. 输入问题。
4. 查看答案、来源引用、原始问题、改写后的问题、检索 chunks 和 rerank 分数。

第一版 Web 工作台使用覆盖式重建：每次重建知识库都会清空旧向量集合，再用当前 `data/raw` 文档重新入库。
````

- [ ] **步骤 3：跑全量测试**

```powershell
python -m pytest
```

预期：全部通过。

- [ ] **步骤 4：提交**

```powershell
git add scripts/serve_web.py README.md
git commit -m "Document web learning workbench"
```

## 任务 7：真实端到端验证

**为什么做：** 单元测试只能证明零件没坏，端到端验证才证明整条 RAG 链路能从浏览器跑通。

**你学到什么：** 一个 RAG Demo 的完成标准不是“代码没报错”，而是“真实文档、真实 embedding、真实检索、真实生成”都能闭环。

**文件：**
- 不主动修改源码。除非验证发现 bug。

- [ ] **步骤 1：启动 Web 服务**

运行：

```powershell
python scripts\serve_web.py
```

预期输出包含：

```text
Uvicorn running on http://127.0.0.1:8000
```

- [ ] **步骤 2：打开页面**

打开：

```text
http://127.0.0.1:8000
```

预期：页面显示 `RAG 学习工作台`，服务状态变成 `服务正常`。

- [ ] **步骤 3：上传学习计划文档**

在页面上传当前 DOCX 学习计划。

预期：文档状态区显示上传成功和保存路径。

- [ ] **步骤 4：重建知识库**

点击 `重建知识库`。

预期类似：

```text
知识库重建完成。
文档数量：1
chunk 数量：30
chunk_size：800
chunk_overlap：100
embedding：real
```

如果文档内容变了，chunk 数量可以不是 30，但必须大于 0。

- [ ] **步骤 5：提问验证**

输入：

```text
第8周的主作品集项目是什么？
```

预期：

- 答案提到 `智能客服知识库助手`。
- 页面显示来源。
- 页面显示 retrieved chunks。
- 至少一个 chunk 来自上传的 DOCX。
- retrieved chunks 显示 rerank 分数。

- [ ] **步骤 6：停止服务**

在运行 Uvicorn 的 PowerShell 窗口按：

```text
Ctrl+C
```

预期：服务正常停止。

## 自检记录

- 设计覆盖：上传、覆盖入库、问答、答案展示、来源展示、问题改写、检索 chunks、rerank 分数、中文错误、测试、真实验证都已经映射到任务。
- 范围控制：登录、多知识库、聊天历史、云部署、完整文档管理、React/Vite 都没有塞进第一版。
- 类型一致：`UploadResponse`、`IngestResponse`、`ChatRequest`、`ChatResponse`、`RetrievedChunkResponse` 在服务、接口、测试和页面中保持一致。
- 已规避 `.gitkeep` 坑：入库前只判断支持格式文件，不把 `.gitkeep` 当作可入库文档。
