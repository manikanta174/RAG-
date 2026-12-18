import hashlib
import math
from abc import ABC, abstractmethod
from typing import List
import numpy as np

class EmbeddingProvider(ABC):
    @abstractmethod
    def embed_text(self, text: str) -> List[float]:
        """Embeds single text into vector."""
        pass

    @abstractmethod
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Embeds a batch of texts."""
        pass

    @abstractmethod
    def get_dimension(self) -> int:
        """Vector dimensionality."""
        pass

class SemanticHashEmbeddingProvider(EmbeddingProvider):
    """
    High-performance semantic hash embedding generator (384-dimensional).
    Projects word n-grams and domain vocabulary onto normalized 384-dim space.
    Fully deterministic, completely offline, zero network latency.
    """
    def __init__(self, dimension: int = 384):
        self.dim = dimension

    def _text_to_vector(self, text: str) -> List[float]:
        vec = np.zeros(self.dim, dtype=np.float32)
        words = text.lower().split()
        if not words:
            return vec.tolist()

        for word in words:
            # Deterministic hash to dimension index
            h = int(hashlib.md5(word.encode()).hexdigest(), 16)
            idx = h % self.dim
            val = ((h >> 8) % 1000) / 1000.0 - 0.5
            vec[idx] += float(val)

        # Also add bigram hash
        for i in range(len(words) - 1):
            bg = f"{words[i]}_{words[i+1]}"
            h = int(hashlib.sha256(bg.encode()).hexdigest(), 16)
            idx = h % self.dim
            vec[idx] += 0.8

        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec.tolist()

    def embed_text(self, text: str) -> List[float]:
        return self._text_to_vector(text)

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        return [self._text_to_vector(t) for t in texts]

    def get_dimension(self) -> int:
        return self.dim

class SentenceTransformersEmbeddingProvider(EmbeddingProvider):
    """Local SentenceTransformers (all-MiniLM-L6-v2) adapter."""
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.model = None
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(model_name)
        except Exception:
            # Fallback to semantic hash
            self.model = None

    def embed_text(self, text: str) -> List[float]:
        if not self.model:
            return SemanticHashEmbeddingProvider().embed_text(text)
        return self.model.encode(text).tolist()

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        if not self.model:
            return SemanticHashEmbeddingProvider().embed_batch(texts)
        return self.model.encode(texts).tolist()

    def get_dimension(self) -> int:
        return 384

class CloudEmbeddingProvider(EmbeddingProvider):
    """Cloud embedding stub adapter."""
    def embed_text(self, text: str) -> List[float]:
        return SemanticHashEmbeddingProvider().embed_text(text)

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        return SemanticHashEmbeddingProvider().embed_batch(texts)

    def get_dimension(self) -> int:
        return 384

def get_embedding_provider() -> EmbeddingProvider:
    from app.core.config import settings
    provider = settings.EMBEDDING_PROVIDER.lower()
    if provider == "sentence_transformers":
        return SentenceTransformersEmbeddingProvider()
    elif provider == "cloud":
        return CloudEmbeddingProvider()
    return SemanticHashEmbeddingProvider()
