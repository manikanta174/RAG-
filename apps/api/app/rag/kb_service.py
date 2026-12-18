import time
import json
import uuid
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session

from app.models.all_models import KBSource, KBChunk
from app.interfaces.vector_store import get_vector_store, VectorPoint, SearchResult
from app.interfaces.embedding_provider import get_embedding_provider
from app.rag.chunker import split_heading_aware_chunks
from app.core.config import settings

def ingest_knowledge_document(
    db: Session,
    title: str,
    category: str,
    industry: str,
    version: str,
    effective_date: str,
    filename: str,
    storage_key: str,
    raw_text: str
) -> KBSource:
    # 1. Create KBSource record
    source = KBSource(
        title=title,
        category=category,
        industry=industry,
        version=version,
        effective_date=effective_date,
        filename=filename,
        storage_key=storage_key,
        chunk_count=0,
        is_active=True
    )
    db.add(source)
    db.flush()

    # 2. Chunk text with heading awareness & overlap
    base_meta = {
        "source_id": source.id,
        "source_title": title,
        "category": category,
        "industry": industry,
        "version": version,
        "effective_date": effective_date
    }
    chunks = split_heading_aware_chunks(raw_text, base_meta)

    # 3. Generate Embeddings & Vector Points
    embedder = get_embedding_provider()
    vector_store = get_vector_store()

    texts_to_embed = [c.content for c in chunks]
    vectors = embedder.embed_batch(texts_to_embed)

    vector_points: List[VectorPoint] = []
    for c, vec in zip(chunks, vectors):
        point_id = f"kb_{source.id}_{c.index}"
        
        chunk_rec = KBChunk(
            source_id=source.id,
            chunk_index=c.index,
            heading=c.heading,
            content=c.content,
            vector_id=point_id,
            metadata_json=json.dumps(c.metadata)
        )
        db.add(chunk_rec)

        vector_points.append(
            VectorPoint(
                id=point_id,
                vector=vec,
                payload={
                    **c.metadata,
                    "heading": c.heading,
                    "content": c.content
                }
            )
        )

    # 4. Upsert into VectorStore
    vector_store.upsert(settings.QDRANT_COLLECTION, vector_points)

    source.chunk_count = len(chunks)
    db.commit()
    db.refresh(source)
    return source

def retrieve_policy_context(
    query: str,
    category: Optional[str] = None,
    industry: Optional[str] = None,
    top_k: int = 5
) -> Tuple[List[SearchResult], float]:
    """
    Retrieves top-k policy chunks using vector similarity and metadata filtering.
    Measures latency to ensure retrieval < 3000 ms per SRS target.
    """
    start_time = time.perf_counter()
    embedder = get_embedding_provider()
    vector_store = get_vector_store()

    query_vec = embedder.embed_text(query)

    filters = {}
    if category and category != "ALL":
        filters["category"] = category
    if industry and industry != "ALL":
        filters["industry"] = industry

    results = vector_store.search(
        collection_name=settings.QDRANT_COLLECTION,
        query_vector=query_vec,
        top_k=top_k,
        filters=filters if filters else None
    )

    elapsed_ms = (time.perf_counter() - start_time) * 1000.0
    return results, elapsed_ms
