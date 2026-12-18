import math
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import numpy as np

class VectorPoint:
    def __init__(self, id: str, vector: List[float], payload: Dict[str, Any]):
        self.id = id
        self.vector = vector
        self.payload = payload

class SearchResult:
    def __init__(self, id: str, score: float, payload: Dict[str, Any]):
        self.id = id
        self.score = score
        self.payload = payload

class VectorStore(ABC):
    @abstractmethod
    def upsert(self, collection_name: str, points: List[VectorPoint]) -> None:
        """Upserts a batch of vector points into the collection."""
        pass

    @abstractmethod
    def search(
        self,
        collection_name: str,
        query_vector: List[float],
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """Performs vector similarity search with metadata filtering."""
        pass

    @abstractmethod
    def delete(self, collection_name: str, point_ids: List[str]) -> None:
        """Deletes vector points by ID."""
        pass

class InMemoryVectorStore(VectorStore):
    """
    In-memory vector store with exact cosine similarity matching.
    Ideal for local development, CI/CD, and offline testing without Qdrant daemon.
    """
    def __init__(self):
        self.collections: Dict[str, Dict[str, VectorPoint]] = {}

    def _get_collection(self, collection_name: str) -> Dict[str, VectorPoint]:
        if collection_name not in self.collections:
            self.collections[collection_name] = {}
        return self.collections[collection_name]

    def upsert(self, collection_name: str, points: List[VectorPoint]) -> None:
        col = self._get_collection(collection_name)
        for pt in points:
            col[str(pt.id)] = pt

    def search(
        self,
        collection_name: str,
        query_vector: List[float],
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        col = self._get_collection(collection_name)
        if not col:
            return []

        q_vec = np.array(query_vector, dtype=np.float32)
        q_norm = np.linalg.norm(q_vec)
        if q_norm > 0:
            q_vec = q_vec / q_norm

        results = []
        for pid, pt in col.items():
            # Apply metadata filters if provided
            if filters:
                match = True
                for k, v in filters.items():
                    if pt.payload.get(k) != v and pt.payload.get(k) != "ALL":
                        match = False
                        break
                if not match:
                    continue

            p_vec = np.array(pt.vector, dtype=np.float32)
            p_norm = np.linalg.norm(p_vec)
            if p_norm > 0:
                p_vec = p_vec / p_norm

            score = float(np.dot(q_vec, p_vec))
            results.append(SearchResult(id=pid, score=score, payload=pt.payload))

        results.sort(key=lambda r: r.score, reverse=True)
        return results[:top_k]

    def delete(self, collection_name: str, point_ids: List[str]) -> None:
        col = self._get_collection(collection_name)
        for pid in point_ids:
            col.pop(str(pid), None)

class QdrantVectorStore(VectorStore):
    """Qdrant client adapter for production vector storage."""
    def __init__(self):
        from app.core.config import settings
        from qdrant_client import QdrantClient
        from qdrant_client.http import models

        self.client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
        self.models = models
        self.vector_size = 384

    def _ensure_collection(self, collection_name: str):
        collections = self.client.get_collections().collections
        exists = any(c.name == collection_name for c in collections)
        if not exists:
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=self.models.VectorParams(
                    size=self.vector_size,
                    distance=self.models.Distance.COSINE
                )
            )

    def upsert(self, collection_name: str, points: List[VectorPoint]) -> None:
        self._ensure_collection(collection_name)
        q_points = [
            self.models.PointStruct(
                id=str(pt.id) if "-" in str(pt.id) else int(pt.id) if str(pt.id).isdigit() else str(pt.id),
                vector=pt.vector,
                payload=pt.payload
            ) for pt in points
        ]
        self.client.upsert(collection_name=collection_name, points=q_points)

    def search(
        self,
        collection_name: str,
        query_vector: List[float],
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        self._ensure_collection(collection_name)
        query_filter = None
        if filters:
            conditions = []
            for k, v in filters.items():
                conditions.append(
                    self.models.FieldCondition(key=k, match=self.models.MatchValue(value=v))
                )
            query_filter = self.models.Filter(must=conditions)

        hits = self.client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            limit=top_k,
            query_filter=query_filter
        )
        return [SearchResult(id=str(h.id), score=h.score, payload=h.payload) for h in hits]

    def delete(self, collection_name: str, point_ids: List[str]) -> None:
        self.client.delete(
            collection_name=collection_name,
            points_selector=self.models.PointIdsList(points=point_ids)
        )

# Stubs for swappable vendors
class PgVectorStoreStub(VectorStore):
    def upsert(self, collection_name: str, points: List[VectorPoint]) -> None: pass
    def search(self, collection_name: str, query_vector: List[float], top_k: int = 5, filters: Optional[Dict[str, Any]] = None) -> List[SearchResult]: return []
    def delete(self, collection_name: str, point_ids: List[str]) -> None: pass

class PineconeVectorStoreStub(VectorStore):
    def upsert(self, collection_name: str, points: List[VectorPoint]) -> None: pass
    def search(self, collection_name: str, query_vector: List[float], top_k: int = 5, filters: Optional[Dict[str, Any]] = None) -> List[SearchResult]: return []
    def delete(self, collection_name: str, point_ids: List[str]) -> None: pass

class WeaviateVectorStoreStub(VectorStore):
    def upsert(self, collection_name: str, points: List[VectorPoint]) -> None: pass
    def search(self, collection_name: str, query_vector: List[float], top_k: int = 5, filters: Optional[Dict[str, Any]] = None) -> List[SearchResult]: return []
    def delete(self, collection_name: str, point_ids: List[str]) -> None: pass

# Global in-memory singleton to preserve embeddings across calls in memory mode
_in_memory_store = InMemoryVectorStore()

def get_vector_store() -> VectorStore:
    from app.core.config import settings
    provider = settings.VECTOR_STORE_PROVIDER.lower()
    if provider == "qdrant":
        try:
            return QdrantVectorStore()
        except Exception:
            # Fallback if Qdrant daemon not connected
            return _in_memory_store
    elif provider == "pgvector":
        return PgVectorStoreStub()
    elif provider == "pinecone":
        return PineconeVectorStoreStub()
    elif provider == "weaviate":
        return WeaviateVectorStoreStub()
    return _in_memory_store
