from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Document:
    text: str
    metadata: dict[str, Any]


@dataclass(frozen=True)
class Chunk:
    text: str
    metadata: dict[str, Any]


@dataclass(frozen=True)
class RetrievedChunk:
    text: str
    metadata: dict[str, Any]
    score: float
