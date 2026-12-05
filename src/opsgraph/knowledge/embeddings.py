"""Pluggable embedding providers for OpsGraph RAG retrieval."""

import hashlib
import math
import re
from typing import Protocol

_TOKEN_RE = re.compile(r"[a-z0-9]+")


class EmbeddingProvider(Protocol):
    """Protocol for text embedding providers."""

    @property
    def name(self) -> str: ...

    @property
    def dimension(self) -> int: ...

    def embed_texts(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class HashingEmbeddingProvider:
    """Deterministic, lightweight L2-normalized feature-hashing embedder.

    Supports both unigram-only and unigram+bigram configurations so retrieval
    experiments run cleanly on CPU and in CI without heavy model downloads.
    """

    def __init__(
        self,
        *,
        name: str = "ngram_hash_256",
        dimension: int = 256,
        include_bigrams: bool = True,
    ) -> None:
        self._name = name
        self._dimension = dimension
        self._include_bigrams = include_bigrams

    @property
    def name(self) -> str:
        return self._name

    @property
    def dimension(self) -> int:
        return self._dimension

    def _embed_single(self, text: str) -> list[float]:
        tokens = _TOKEN_RE.findall(text.lower())
        features: list[tuple[str, float]] = [(tok, 1.0) for tok in tokens]
        if self._include_bigrams and len(tokens) > 1:
            for idx in range(len(tokens) - 1):
                features.append((f"{tokens[idx]}_{tokens[idx + 1]}", 1.5))

        vector = [0.0] * self._dimension
        for feat, weight in features:
            digest = hashlib.sha256(feat.encode("utf-8")).digest()
            bucket = int.from_bytes(digest[:4], "big") % self._dimension
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vector[bucket] += sign * weight

        norm = math.sqrt(sum(v * v for v in vector))
        if norm > 0.0:
            return [v / norm for v in vector]
        return vector

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_single(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed_single(text)


def create_embedding_provider(config_name: str = "ngram_hash_256") -> EmbeddingProvider:
    """Factory returning a named embedding configuration."""
    if config_name == "unigram_hash_128":
        return HashingEmbeddingProvider(
            name="unigram_hash_128",
            dimension=128,
            include_bigrams=False,
        )
    if config_name == "ngram_hash_256":
        return HashingEmbeddingProvider(
            name="ngram_hash_256",
            dimension=256,
            include_bigrams=True,
        )
    raise ValueError(f"Unsupported embedding configuration: '{config_name}'")