from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(slots=True)
class Document:
    id: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


class VectorStorePort(Protocol):
    def upsert(self, docs: list[Document]) -> None:
        ...

    def search(self, query: str, k: int = 5) -> list[Document]:
        ...

    def healthcheck(self) -> bool:
        ...
