from __future__ import annotations

from pydantic import Field
from ...core.base_config import BaseConfig
from ...storages.vectore_stores.base import LocalVectorStore
from ..embeddings.base import TfidfEmbedding
from ..schema import Document


class VectorRetriever(BaseConfig):
    """Fit a shared TF-IDF vocabulary, then perform exact cosine retrieval."""

    embedding: TfidfEmbedding = Field(default_factory=TfidfEmbedding)
    store: LocalVectorStore = Field(default_factory=LocalVectorStore)

    def index(self, documents: list[Document]) -> None:
        self.store = LocalVectorStore()
        self.embedding = TfidfEmbedding(max_features=self.embedding.max_features)
        if not documents:
            return
        vectors = self.embedding.fit_transform([doc.text for doc in documents])
        self.store.add(vectors, [doc.id for doc in documents],
                       [{**doc.metadata, "text": doc.text} for doc in documents])

    def retrieve(self, query: str, top_k: int = 5) -> list[dict]:
        if not query.strip() or top_k <= 0 or self.embedding._vectorizer is None:
            return []
        hits = self.store.search(self.embedding.transform([query]), top_k=top_k)
        return [
            {"id": hit["id"], "text": hit["metadata"].get("text", ""),
             "metadata": {k: v for k, v in hit["metadata"].items() if k != "text"},
             "score": hit["score"]}
            for hit in hits
        ]
