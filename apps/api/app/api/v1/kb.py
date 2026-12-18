from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role, get_client_ip
from app.models.all_models import KBSource, KBChunk, User, UserRole
from app.schemas.schemas import KBSourceResponse
from app.rag.kb_service import ingest_knowledge_document, retrieve_policy_context
from app.interfaces.vector_store import get_vector_store
from app.services.audit_service import log_audit_event
from app.core.config import settings

router = APIRouter(prefix="/kb", tags=["Knowledge Base"])

@router.post("/upload", response_model=KBSourceResponse)
async def upload_kb_document(
    request: Request,
    title: str = Form(...),
    category: str = Form(...),  # company_norm, industry_rule, bank_condition, srs
    industry: str = Form("ALL"),
    version: str = Form("1.0"),
    effective_date: str = Form("2026-01-01"),
    file: UploadFile = File(...),
    current_user: User = Depends(require_role(["ADMIN"])),
    db: Session = Depends(get_db)
):
    ip = get_client_ip(request)
    file_bytes = await file.read()
    filename = file.filename or f"kb_{category}.txt"

    # Extract text from PDF, MD, or TXT
    raw_text = ""
    if filename.lower().endswith(".pdf") or file_bytes.startswith(b"%PDF-"):
        from app.interfaces.ocr_provider import get_ocr_provider
        ocr = get_ocr_provider()
        res = ocr.extract_text(file_bytes, filename)
        raw_text = res.text
    else:
        raw_text = file_bytes.decode("utf-8", errors="ignore")

    storage_key = f"kb/{category}/{filename}"
    from app.interfaces.file_storage import get_file_storage
    get_file_storage().save_file(file_bytes, storage_key)

    source = ingest_knowledge_document(
        db=db,
        title=title,
        category=category,
        industry=industry,
        version=version,
        effective_date=effective_date,
        filename=filename,
        storage_key=storage_key,
        raw_text=raw_text
    )

    log_audit_event(
        db=db,
        action="KB_DOCUMENT_INGESTED",
        resource_type="KB_SOURCE",
        resource_id=str(source.id),
        user=current_user,
        ip_address=ip,
        details={"title": title, "category": category, "chunks": source.chunk_count}
    )

    return source

@router.get("/sources", response_model=List[KBSourceResponse])
def list_kb_sources(
    category: Optional[str] = None,
    industry: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    q = db.query(KBSource).filter(KBSource.is_active == True)
    if category:
        q = q.filter(KBSource.category == category)
    if industry:
        q = q.filter(KBSource.industry.in_([industry, "ALL"]))
    return q.order_by(KBSource.created_at.desc()).all()

@router.get("/sources/{id}/chunks")
def get_source_chunks(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    chunks = db.query(KBChunk).filter(KBChunk.source_id == id).order_by(KBChunk.chunk_index.asc()).all()
    return [
        {
            "id": c.id,
            "chunk_index": c.chunk_index,
            "heading": c.heading,
            "content": c.content,
            "vector_id": c.vector_id
        } for c in chunks
    ]

@router.post("/search")
def test_kb_retrieval(
    query: str = Form(...),
    category: Optional[str] = Form(None),
    industry: Optional[str] = Form(None),
    top_k: int = Form(5),
    current_user: User = Depends(get_current_user)
):
    hits, latency_ms = retrieve_policy_context(query=query, category=category, industry=industry, top_k=top_k)
    return {
        "query": query,
        "latency_ms": round(latency_ms, 2),
        "target_met": latency_ms < 3000.0,
        "total_results": len(hits),
        "results": [
            {
                "id": h.id,
                "score": round(float(h.score), 4),
                "heading": h.payload.get("heading", ""),
                "content": h.payload.get("content", ""),
                "category": h.payload.get("category", ""),
                "source_title": h.payload.get("source_title", "")
            } for h in hits
        ]
    }

@router.delete("/sources/{id}")
def delete_kb_source(
    id: int,
    request: Request,
    current_user: User = Depends(require_role(["ADMIN"])),
    db: Session = Depends(get_db)
):
    ip = get_client_ip(request)
    source = db.query(KBSource).filter(KBSource.id == id).first()
    if not source:
        raise HTTPException(status_code=404, detail="KB Source not found")

    # Delete vector points
    chunks = db.query(KBChunk).filter(KBChunk.source_id == id).all()
    vector_ids = [c.vector_id for c in chunks]
    get_vector_store().delete(settings.QDRANT_COLLECTION, vector_ids)

    # Delete source (cascades to chunks)
    db.delete(source)
    db.commit()

    log_audit_event(
        db=db,
        action="KB_SOURCE_DELETED",
        resource_type="KB_SOURCE",
        resource_id=str(id),
        user=current_user,
        ip_address=ip,
        details={"title": source.title}
    )

    return {"message": "KB Source deleted successfully"}
