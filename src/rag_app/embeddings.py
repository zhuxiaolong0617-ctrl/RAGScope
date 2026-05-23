from hashlib import sha256
from typing import Protocol

import httpx


class EmbeddingModel(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError

    def embed_query(self, text: str) -> list[float]:
        raise NotImplementedError


class DeterministicEmbedding:
    def __init__(self, dimensions: int = 16):
        if dimensions <= 0:
            raise ValueError("dimensions must be greater than 0.")
        self.dimensions = dimensions

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        digest = sha256(text.encode("utf-8")).digest()
        values: list[float] = []
        while len(values) < self.dimensions:
            for byte in digest:
                values.append((byte / 127.5) - 1.0)
                if len(values) == self.dimensions:
                    break
            digest = sha256(digest).digest()
        return values


class OpenAICompatibleEmbedding:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        batch_size: int = 10,
        http_client: httpx.Client | None = None,
    ):
        if not base_url:
            raise ValueError("base_url is required.")
        if not api_key:
            raise ValueError("api_key is required.")
        if not model:
            raise ValueError("model is required.")
        if batch_size <= 0:
            raise ValueError("batch_size must be greater than 0.")
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.batch_size = batch_size
        self.http_client = http_client or httpx.Client(timeout=30.0)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        embeddings: list[list[float]] = []
        for start in range(0, len(texts), self.batch_size):
            batch = texts[start : start + self.batch_size]
            embeddings.extend(self._embed_batch(batch))
        return embeddings

    def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        response = self.http_client.post(
            f"{self.base_url}/embeddings",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={"model": self.model, "input": texts},
        )
        if response.status_code >= 400:
            raise RuntimeError(
                f"Embedding API request failed with status {response.status_code}: "
                f"{response.text}"
            )

        payload = response.json()
        return [item["embedding"] for item in payload["data"]]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]
