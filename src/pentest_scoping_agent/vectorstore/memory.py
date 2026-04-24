from __future__ import annotations

from .base import Document, VectorStorePort


class InMemoryVectorStore(VectorStorePort):
    def __init__(self) -> None:
        self._docs: dict[str, Document] = {}

    def upsert(self, docs: list[Document]) -> None:
        for doc in docs:
            self._docs[doc.id] = doc

    def search(self, query: str, k: int = 5) -> list[Document]:
        query_lower = query.lower()
        matches = [
            doc for doc in self._docs.values() if query_lower in doc.text.lower()
        ]
        return matches[:k]

    def healthcheck(self) -> bool:
        return True
