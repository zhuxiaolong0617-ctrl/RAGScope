from pathlib import Path

import pytest

from rag_app.config import AppConfig, load_config


def test_load_config_reads_environment_values(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_BASE_URL", "https://example.test/v1")
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("CHAT_MODEL", "qwen-flash")
    monkeypatch.setenv("EMBEDDING_MODEL", "text-embedding-v4")
    monkeypatch.setenv("CHROMA_DIR", str(tmp_path / "chroma"))
    monkeypatch.setenv("CHUNK_SIZE", "600")
    monkeypatch.setenv("CHUNK_OVERLAP", "80")
    monkeypatch.setenv("TOP_K", "5")

    config = load_config(env_file=tmp_path / "missing.env")

    assert config == AppConfig(
        llm_base_url="https://example.test/v1",
        llm_api_key="test-key",
        chat_model="qwen-flash",
        embedding_model="text-embedding-v4",
        chroma_dir=tmp_path / "chroma",
        chunk_size=600,
        chunk_overlap=80,
        top_k=5,
    )


def test_load_config_uses_learning_project_defaults(monkeypatch, tmp_path):
    for key in [
        "LLM_BASE_URL",
        "LLM_API_KEY",
        "CHAT_MODEL",
        "EMBEDDING_MODEL",
        "CHROMA_DIR",
        "CHUNK_SIZE",
        "CHUNK_OVERLAP",
        "TOP_K",
    ]:
        monkeypatch.delenv(key, raising=False)

    config = load_config(env_file=tmp_path / "missing.env")

    assert config.llm_base_url == "https://dashscope.aliyuncs.com/compatible-mode/v1"
    assert config.llm_api_key == ""
    assert config.chat_model == "qwen-flash"
    assert config.embedding_model == "text-embedding-v4"
    assert config.chroma_dir == Path("data/chroma")
    assert config.chunk_size == 800
    assert config.chunk_overlap == 100
    assert config.top_k == 4


@pytest.mark.parametrize(
    ("chunk_size", "chunk_overlap"),
    [
        ("0", "0"),
        ("800", "-1"),
        ("100", "100"),
        ("100", "120"),
    ],
)
def test_load_config_rejects_invalid_chunk_settings(
    monkeypatch, tmp_path, chunk_size, chunk_overlap
):
    monkeypatch.setenv("CHUNK_SIZE", chunk_size)
    monkeypatch.setenv("CHUNK_OVERLAP", chunk_overlap)

    with pytest.raises(ValueError, match="CHUNK_SIZE and CHUNK_OVERLAP"):
        load_config(env_file=tmp_path / "missing.env")


def test_load_config_rejects_invalid_top_k(monkeypatch, tmp_path):
    monkeypatch.setenv("TOP_K", "0")

    with pytest.raises(ValueError, match="TOP_K"):
        load_config(env_file=tmp_path / "missing.env")
