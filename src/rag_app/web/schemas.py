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
