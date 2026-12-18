from fastapi import APIRouter
from app.api.v1.auth import router as auth_router
from app.api.v1.applications import router as applications_router
from app.api.v1.documents import router as documents_router
from app.api.v1.verification import router as verification_router
from app.api.v1.kb import router as kb_router
from app.api.v1.loan_history import router as loan_history_router
from app.api.v1.assistant import router as assistant_router
from app.api.v1.admin import router as admin_router
from app.api.v1.audit import router as audit_router

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(auth_router)
api_v1_router.include_router(applications_router)
api_v1_router.include_router(documents_router)
api_v1_router.include_router(verification_router)
api_v1_router.include_router(kb_router)
api_v1_router.include_router(loan_history_router)
api_v1_router.include_router(assistant_router)
api_v1_router.include_router(admin_router)
api_v1_router.include_router(audit_router)
