from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any
from pydantic import PrivateAttr
from ...core.base_config import BaseConfig


class VectorStore(BaseConfig, ABC):
    """Common vector-store API with support for sparse vectors."""

    @abstractmethod
    def add(self, vectors: Any, ids: list[str], metadata: list[dict[str, Any]] | None = None) -> None:
        raise NotImplementedError

    @abstractmethod
    def search(self, query: Any, top_k: int = 5) -> list[dict[str, Any]]:
        raise NotImplementedError


class LocalVectorStore(VectorStore):
    """Exact cosine search delegated to scikit-learn with stable tie breaking."""

    _vectors: Any = PrivateAttr(default=None)
    _ids: list[str] = PrivateAttr(default_factory=list)
    _metadata: list[dict[str, Any]] = PrivateAttr(default_factory=list)

    def add(self, vectors: Any, ids: list[str], metadata: list[dict[str, Any]] | None = None) -> None:
        import numpy as np
        from scipy.sparse import csr_matrix, vstack
        matrix = csr_matrix(vectors, dtype=float)
        if matrix.ndim != 2 or matrix.shape[0] != len(ids):
            raise ValueError("Each vector must have exactly one ID")
        if metadata is not None and len(metadata) != len(ids):
            raise ValueError("Each vector must have exactly one metadata record")
        if len(set(ids)) != len(ids) or set(ids).intersection(self._ids):
            raise ValueError("Vector IDs must be unique")
        if not np.isfinite(matrix.data).all():
            raise ValueError("Vectors must contain only finite values")
        if self._vectors is not None and matrix.shape[1] != self._vectors.shape[1]:
            raise ValueError("Vectors must share one fitted vocabulary/dimension")
        self._vectors = matrix if self._vectors is None else vstack([self._vectors, matrix])
        self._ids.extend(ids)
        self._metadata.extend(metadata or [{} for _ in ids])

    def search(self, query: Any, top_k: int = 5) -> list[dict[str, Any]]:
        import numpy as np
        from scipy.sparse import csr_matrix
        from sklearn.preprocessing import normalize
        from sklearn.utils.extmath import safe_sparse_dot
        if top_k <= 0 or self._vectors is None or not self._ids:
            return []
        matrix = csr_matrix(query, dtype=float)
        if matrix.shape != (1, self._vectors.shape[1]):
            raise ValueError("Query must be one vector of the indexed dimension")
        if not np.isfinite(matrix.data).all():
            raise ValueError("Query must contain only finite values")
        # Cosine is the inner product of L2-normalized vectors. Reuse sklearn's
        # normalization/sparse kernel without importing its optional compiled
        # pairwise-distance accelerators (restricted on some Windows hosts).
        scores = safe_sparse_dot(
            normalize(matrix), normalize(self._vectors).T, dense_output=True
        ).ravel()
        ranked = np.argsort(-scores, kind="stable")[:top_k]
        return [
            {"id": self._ids[i], "score": float(scores[i]), "metadata": dict(self._metadata[i])}
            for i in ranked if scores[i] > 0
        ]
