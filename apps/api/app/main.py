import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.database import engine, Base
from app.api.v1 import api_v1_router
from app.models.all_models import *

def _hydrate_in_memory_vector_store():
    """Populate the in-memory vector store from persisted KBChunk rows on cold start."""
    if settings.VECTOR_STORE_PROVIDER.lower() != "memory":
        return

    from app.core.database import SessionLocal
    from app.interfaces.embedding_provider import get_embedding_provider
    from app.interfaces.vector_store import VectorPoint, get_vector_store
    from app.models.all_models import KBChunk, KBSource

    vector_store = get_vector_store()
    col = getattr(vector_store, "collections", {}).get(settings.QDRANT_COLLECTION)
    if col:
        return

    db = SessionLocal()
    try:
        rows = (
            db.query(KBChunk, KBSource)
            .join(KBSource, KBChunk.source_id == KBSource.id)
            .filter(KBSource.is_active == True)
            .all()
        )
        if not rows:
            return
        embedder = get_embedding_provider()
        vectors = embedder.embed_batch([chunk.content for chunk, _ in rows])
        points = [
            VectorPoint(
                id=chunk.vector_id,
                vector=vec,
                payload={
                    "source_id": source.id,
                    "source_title": source.title,
                    "category": source.category,
                    "industry": source.industry,
                    "version": source.version,
                    "effective_date": source.effective_date,
                    "heading": chunk.heading,
                    "content": chunk.content,
                },
            )
            for (chunk, source), vec in zip(rows, vectors)
        ]
        vector_store.upsert(settings.QDRANT_COLLECTION, points)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        # Initialize DB tables
        Base.metadata.create_all(bind=engine)

        # Auto-seed if running empty database
        from app.seed.seed_data import seed_database
        seed_database()

        _hydrate_in_memory_vector_store()
    except Exception as exc:
        print(f"[Lifespan] Startup initialization warning: {exc}")

    yield

app = FastAPI(
    title="LoanVerify RAG API",
    description="AI-assisted NBFC Industry Loan Document Verification & RAG Engine",
    version="1.0.0",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Timing & Audit Header Middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.perf_counter()
    response = await call_next(request)
    process_time = (time.perf_counter() - start_time) * 1000.0
    response.headers["X-Process-Time-Ms"] = str(round(process_time, 2))
    return response

# Consistent Error Format Handler
@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": True,
            "message": str(exc),
            "type": exc.__class__.__name__
        }
    )

# Include API v1 router
app.include_router(api_v1_router)

@app.get("/")
def root():
    return {
        "app": settings.APP_NAME,
        "version": "1.0.0",
        "docs": "/docs",
        "status": "OPERATIONAL",
        "hard_boundary": "AI output is a recommendation only. Approval and disbursement require human authorization."
    }
