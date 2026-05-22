from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv


DEFAULT_LLM_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
DEFAULT_CHAT_MODEL = "qwen-flash"
DEFAULT_EMBEDDING_MODEL = "text-embedding-v4"
DEFAULT_CHROMA_DIR = Path("data/chroma")
DEFAULT_CHUNK_SIZE = 800
DEFAULT_CHUNK_OVERLAP = 100
DEFAULT_TOP_K = 4


@dataclass(frozen=True)
class AppConfig:
    llm_base_url: str
    llm_api_key: str
    chat_model: str
    embedding_model: str
    chroma_dir: Path
    chunk_size: int
    chunk_overlap: int
    top_k: int


def load_config(env_file: str | Path = ".env") -> AppConfig:
    load_dotenv(env_file)

    chunk_size = _read_int("CHUNK_SIZE", DEFAULT_CHUNK_SIZE)
    chunk_overlap = _read_int("CHUNK_OVERLAP", DEFAULT_CHUNK_OVERLAP)
    top_k = _read_int("TOP_K", DEFAULT_TOP_K)

    if chunk_size <= 0 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "CHUNK_SIZE and CHUNK_OVERLAP must satisfy: "
            "CHUNK_SIZE > 0 and 0 <= CHUNK_OVERLAP < CHUNK_SIZE."
        )
    if top_k <= 0:
        raise ValueError("TOP_K must be greater than 0.")

    return AppConfig(
        llm_base_url=os.getenv("LLM_BASE_URL", DEFAULT_LLM_BASE_URL),
        llm_api_key=os.getenv("LLM_API_KEY", ""),
        chat_model=os.getenv("CHAT_MODEL", DEFAULT_CHAT_MODEL),
        embedding_model=os.getenv("EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL),
        chroma_dir=Path(os.getenv("CHROMA_DIR", str(DEFAULT_CHROMA_DIR))),
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        top_k=top_k,
    )


def _read_int(name: str, default: int) -> int:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    try:
        return int(raw_value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer.") from exc
