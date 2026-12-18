from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role, get_client_ip
from app.models.all_models import Application, Message, User, UserRole
from app.schemas.schemas import (
    MailbackCreateRequest, MailbackResponse, ChatRequest,
    ChatResponse, AudioBriefingResponse
)
from app.services.assistant_service import (
    generate_plain_language_summary, generate_audio_briefing_script,
    draft_mailback_notice, send_smtp_email, chat_with_application
)
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/assistant", tags=["Assistant & Notifications"])

@router.get("/application/{id}/summary")
def get_application_summary(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    app = db.query(Application).filter(Application.id == id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    if current_user.role == UserRole.CUSTOMER and app.applicant_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    summary_md = generate_plain_language_summary(app)
    return {"application_id": id, "summary_markdown": summary_md}

@router.get("/application/{id}/audio-briefing", response_model=AudioBriefingResponse)
def get_audio_briefing(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    app = db.query(Application).filter(Application.id == id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    return generate_audio_briefing_script(app)

@router.get("/application/{id}/draft-mailback")
def get_draft_mailback(
    id: int,
    missing_doc: Optional[str] = None,
    current_user: User = Depends(require_role(["OFFICER", "ADMIN"])),
    db: Session = Depends(get_db)
):
    app = db.query(Application).filter(Application.id == id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    draft = draft_mailback_notice(app, missing_doc_type=missing_doc)
    return draft

@router.post("/application/{id}/send-mailback", response_model=MailbackResponse)
def send_mailback(
    id: int,
    req: MailbackCreateRequest,
    request: Request,
    current_user: User = Depends(require_role(["OFFICER", "ADMIN"])),
    db: Session = Depends(get_db)
):
    ip = get_client_ip(request)
    app = db.query(Application).filter(Application.id == id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    # Send email via SMTP (MailHog)
    send_smtp_email(req.recipient_email, req.subject, req.body)

    # Persist message record
    msg = Message(
        application_id=app.id,
        sender_user_id=current_user.id,
        recipient_email=req.recipient_email,
        subject=req.subject,
        body=req.body,
        message_type="MAILBACK",
        status="SENT"
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)

    log_audit_event(
        db=db,
        action="MAILBACK_SENT",
        resource_type="MESSAGE",
        resource_id=str(msg.id),
        user=current_user,
        ip_address=ip,
        details={"recipient": req.recipient_email, "subject": req.subject}
    )

    return msg

@router.post("/application/{id}/chat", response_model=ChatResponse)
def chat_application(
    id: int,
    req: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    app = db.query(Application).filter(Application.id == id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    if current_user.role == UserRole.CUSTOMER and app.applicant_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    return chat_with_application(app, req.question)

@router.get("/application/{id}/messages", response_model=List[MailbackResponse])
def get_application_messages(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    msgs = db.query(Message).filter(Message.application_id == id).order_by(Message.created_at.desc()).all()
    return msgs
