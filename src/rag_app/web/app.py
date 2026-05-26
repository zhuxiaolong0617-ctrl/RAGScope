from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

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

    return app


app = create_app()
