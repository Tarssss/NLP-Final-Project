from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any
from pydantic import PrivateAttr
from ...core.base_config import BaseConfig


class BaseEmbedding(BaseConfig, ABC):
    """Embedding interface; each implementation states its vector semantics."""

    @abstractmethod
    def embed(self, text: str) -> list[float]:
        raise NotImplementedError


class TfidfEmbedding(BaseEmbedding):
    """Corpus-fitted lexical vectors; no neural semantics or model downloads.

    Character n-grams support English and Chinese using scikit-learn.
    """

    max_features: int = 20000
    _vectorizer: Any = PrivateAttr(default=None)

    def fit_transform(self, texts: list[str]) -> Any:
        from sklearn.feature_extraction.text import TfidfVectorizer
        self._vectorizer = TfidfVectorizer(
            analyzer="char", ngram_range=(1, 3), sublinear_tf=True,
            max_features=self.max_features, norm="l2",
        )
        return self._vectorizer.fit_transform(texts)

    def transform(self, texts: list[str]) -> Any:
        if self._vectorizer is None:
            raise RuntimeError("Fit the TF-IDF vocabulary before querying it")
        return self._vectorizer.transform(texts)

    def embed(self, text: str) -> list[float]:
        return self.transform([text]).toarray()[0].tolist()
