"""Notifications (idempotent actions), Partner Referral & Permission System, and Gemini AI Orchestrator routes."""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.orchestrator import run_ai_orchestrator
from app.core.database import get_db
from app.core.security import generate_referral_code, get_current_user, hash_invite_token
from app.models.models import (
    AIConversation,
    AIMessage,
    Appointment,
    BabyProfile,
    DocumentExtraction,
    MedicalDocument,
    Notification,
    NotificationPreference,
    PartnerAccessLog,
    PartnerInvitation,
    PartnerPermission,
    PartnerRelationship,
    PregnancyProfile,
    UserProfile,
)
from app.notifications.fcm import process_notification_action
from app.nutrition.engine import compute_weekly_analysis
from app.services.timeline_service import get_current_stage

router = APIRouter(tags=["Notifications, Partner & AI"])


# ==============================================================================
# NOTIFICATIONS
# ==============================================================================
class NotificationActionRequest(BaseModel):
    notification_id: str
    action: str
    idempotency_key: str = Field(min_length=4, max_length=120)


@router.get("/notifications")
def list_notifications(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    pref = db.query(NotificationPreference).filter(NotificationPreference.user_id == user.id).first()
    return {
        "notifications": [
            {
                "id": n.id,
                "notification_type": n.notification_type,
                "title": n.title,
                "body": n.body,
                "safe_lockscreen_body": n.safe_lockscreen_body,
                "action_options": n.action_options or [],
                "is_read": n.is_read,
                "status": n.status,
                "scheduled_for": n.scheduled_for.isoformat(),
                "related_entity_type": n.related_entity_type,
                "related_entity_id": n.related_entity_id,
            }
            for n in rows
        ],
        "preferences": {
            "push_enabled": pref.push_enabled if pref else True,
            "food_reminders": pref.food_reminders if pref else True,
            "medicine_reminders": pref.medicine_reminders if pref else True,
            "appointment_reminders": pref.appointment_reminders if pref else True,
            "symptom_checkins": pref.symptom_checkins if pref else True,
            "baby_reminders": pref.baby_reminders if pref else True,
            "quiet_hours_start": pref.quiet_hours_start if pref else "22:00",
            "quiet_hours_end": pref.quiet_hours_end if pref else "07:00",
        },
    }


@router.post("/notifications/{notif_id}/read")
def mark_read(notif_id: str, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found")
    n.is_read = True
    db.commit()
    return {"id": n.id, "is_read": True}


@router.post("/notifications/action")
def handle_notification_action(payload: NotificationActionRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        return process_notification_action(
            db,
            user_id=user.id,
            notification_id=payload.notification_id,
            action=payload.action,
            idempotency_key=payload.idempotency_key,
        )
    except LookupError:
        raise HTTPException(status_code=404, detail="Notification not found")


@router.put("/notifications/preferences")
def update_notification_preferences(payload: dict, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    pref = db.query(NotificationPreference).filter(NotificationPreference.user_id == user.id).first()
    if not pref:
        pref = NotificationPreference(user_id=user.id)
        db.add(pref)
    for key in ("push_enabled", "food_reminders", "medicine_reminders", "appointment_reminders", "symptom_checkins", "baby_reminders", "quiet_hours_start", "quiet_hours_end", "fcm_token"):
        if key in payload:
            setattr(pref, key, payload[key])
    db.commit()
    return {"updated": True}


# ==============================================================================
# PARTNER REFERRAL & PERMISSION SYSTEM
# ==============================================================================
@router.post("/partner/invitation")
def create_partner_invitation(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    code = generate_referral_code(6)
    raw_token = secrets.token_urlsafe(24)
    inv = PartnerInvitation(
        mother_id=user.id,
        referral_code=code,
        token_hash=hash_invite_token(raw_token),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=72),
        max_uses=1,
        status="active",
    )
    db.add(inv)
    db.commit()
    return {
        "id": inv.id,
        "referral_code": code,
        "invitation_link": f"/family/join?code={code}",
        "expires_at": inv.expires_at.isoformat(),
        "note": "Entering this code only submits a connection request. You must approve it and choose what to share.",
    }


@router.post("/partner/join")
def join_with_referral(payload: dict, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    code = str(payload.get("referral_code", "")).strip().upper()
    inv = db.query(PartnerInvitation).filter(PartnerInvitation.referral_code == code, PartnerInvitation.status == "active").first()
    if not inv:
        raise HTTPException(status_code=404, detail="Invalid or already used referral code.")
    if inv.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        inv.status = "expired"
        db.commit()
        raise HTTPException(status_code=400, detail="This referral code has expired.")
    if inv.mother_id == user.id:
        raise HTTPException(status_code=400, detail="You cannot connect to your own account.")

    existing = (
        db.query(PartnerRelationship)
        .filter(PartnerRelationship.mother_id == inv.mother_id, PartnerRelationship.partner_id == user.id)
        .first()
    )
    if existing:
        existing.status = "pending"
        rel = existing
    else:
        rel = PartnerRelationship(
            mother_id=inv.mother_id,
            partner_id=user.id,
            invitation_id=inv.id,
            status="pending",
        )
        db.add(rel)
        db.flush()
        db.add(PartnerPermission(relationship_id=rel.id))

    inv.uses_count += 1
    if inv.uses_count >= inv.max_uses:
        inv.status = "used"
    db.add(PartnerAccessLog(relationship_id=rel.id, actor_id=user.id, action="requested_connection", resource="invitation"))
    db.commit()
    return {
        "relationship_id": rel.id,
        "status": "pending",
        "message": "Connection request sent. Waiting for maternal approval before any data is shared.",
    }


@router.get("/partner/connection")
def get_partner_connections(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    as_mother = db.query(PartnerRelationship).filter(PartnerRelationship.mother_id == user.id).all()
    as_partner = db.query(PartnerRelationship).filter(PartnerRelationship.partner_id == user.id).all()
    invitations = (
        db.query(PartnerInvitation)
        .filter(PartnerInvitation.mother_id == user.id, PartnerInvitation.status == "active")
        .order_by(PartnerInvitation.created_at.desc())
        .all()
    )

    def _serialize(rel: PartnerRelationship) -> dict:
        partner_user = db.query(UserProfile).filter(UserProfile.id == rel.partner_id).first()
        mother_user = db.query(UserProfile).filter(UserProfile.id == rel.mother_id).first()
        perm = db.query(PartnerPermission).filter(PartnerPermission.relationship_id == rel.id).first()
        logs = (
            db.query(PartnerAccessLog)
            .filter(PartnerAccessLog.relationship_id == rel.id)
            .order_by(PartnerAccessLog.created_at.desc())
            .limit(10)
            .all()
        )
        return {
            "id": rel.id,
            "status": rel.status,
            "mother_name": mother_user.full_name if mother_user else "Mother",
            "partner_name": partner_user.full_name or partner_user.email if partner_user else "Partner",
            "partner_email": partner_user.email if partner_user else None,
            "permissions": (
                {
                    "share_pregnancy_progress": perm.share_pregnancy_progress,
                    "share_appointments": perm.share_appointments,
                    "share_food_schedule": perm.share_food_schedule,
                    "share_nutrition_progress": perm.share_nutrition_progress,
                    "share_reminders": perm.share_reminders,
                    "share_baby_development": perm.share_baby_development,
                    "share_medical_documents": perm.share_medical_documents,
                    "share_mental_health": perm.share_mental_health,
                    "share_personal_notes": perm.share_personal_notes,
                }
                if perm
                else {}
            ),
            "access_logs": [
                {"action": l.action, "resource": l.resource, "at": l.created_at.isoformat()}
                for l in logs
            ],
        }

    return {
        "as_mother": [_serialize(r) for r in as_mother],
        "as_partner": [_serialize(r) for r in as_partner],
        "active_invitations": [
            {"id": i.id, "referral_code": i.referral_code, "expires_at": i.expires_at.isoformat()}
            for i in invitations
        ],
    }


@router.post("/partner/approve")
def approve_partner(payload: dict, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    rel_id = payload.get("relationship_id")
    decision = payload.get("decision", "approved")
    if decision not in ("approved", "rejected"):
        raise HTTPException(status_code=400, detail="Decision must be approved or rejected.")
    rel = db.query(PartnerRelationship).filter(PartnerRelationship.id == rel_id, PartnerRelationship.mother_id == user.id).first()
    if not rel:
        raise HTTPException(status_code=404, detail="Partner request not found")
    rel.status = decision
    db.add(PartnerAccessLog(relationship_id=rel.id, actor_id=user.id, action=f"mother_{decision}", resource="relationship"))
    db.commit()
    return {"id": rel.id, "status": rel.status}


@router.put("/partner/permissions")
def update_partner_permissions(payload: dict, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    rel_id = payload.get("relationship_id")
    rel = db.query(PartnerRelationship).filter(PartnerRelationship.id == rel_id, PartnerRelationship.mother_id == user.id).first()
    if not rel:
        raise HTTPException(status_code=404, detail="Relationship not found")
    perm = db.query(PartnerPermission).filter(PartnerPermission.relationship_id == rel.id).first()
    if not perm:
        perm = PartnerPermission(relationship_id=rel.id)
        db.add(perm)
    for k in (
        "share_pregnancy_progress",
        "share_appointments",
        "share_food_schedule",
        "share_nutrition_progress",
        "share_reminders",
        "share_baby_development",
    ):
        if k in payload:
            setattr(perm, k, bool(payload[k]))
    # Keep private domains strictly off unless explicitly controlled
    perm.share_medical_documents = False
    perm.share_mental_health = False
    perm.share_personal_notes = False
    db.add(PartnerAccessLog(relationship_id=rel.id, actor_id=user.id, action="permissions_updated", resource="permissions"))
    db.commit()
    return {"updated": True}


@router.delete("/partner/connection")
def disconnect_partner(relationship_id: str, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    rel = (
        db.query(PartnerRelationship)
        .filter(
            PartnerRelationship.id == relationship_id,
            (PartnerRelationship.mother_id == user.id) | (PartnerRelationship.partner_id == user.id),
        )
        .first()
    )
    if not rel:
        raise HTTPException(status_code=404, detail="Relationship not found")
    rel.status = "disconnected"
    db.add(PartnerAccessLog(relationship_id=rel.id, actor_id=user.id, action="disconnected", resource="relationship"))
    db.commit()
    return {"disconnected": True}


@router.get("/partner/dashboard")
def get_partner_shared_dashboard(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    """Returns ONLY the explicitly permitted data for an approved partner."""
    rel = (
        db.query(PartnerRelationship)
        .filter(PartnerRelationship.partner_id == user.id, PartnerRelationship.status == "approved")
        .first()
    )
    if not rel:
        raise HTTPException(status_code=403, detail="No approved maternal connection found.")

    perm = db.query(PartnerPermission).filter(PartnerPermission.relationship_id == rel.id).first()
    mother = db.query(UserProfile).filter(UserProfile.id == rel.mother_id).first()
    stage = get_current_stage(db, rel.mother_id)

    shared: dict = {"mother_name": mother.full_name if mother else "Mother", "stage": stage, "private_data_hidden": True}
    if perm and perm.share_pregnancy_progress:
        preg = db.query(PregnancyProfile).filter(PregnancyProfile.user_id == rel.mother_id, PregnancyProfile.is_active.is_(True)).first()
        shared["pregnancy_progress"] = (
            {"current_week": preg.current_week, "expected_delivery_date": preg.expected_delivery_date.isoformat() if preg.expected_delivery_date else None}
            if preg
            else None
        )
    if perm and perm.share_appointments:
        appts = (
            db.query(Appointment)
            .filter(Appointment.user_id == rel.mother_id, Appointment.status == "upcoming")
            .order_by(Appointment.scheduled_date.asc())
            .limit(5)
            .all()
        )
        shared["upcoming_appointments"] = [
            {"title": a.title, "date": a.scheduled_date.isoformat(), "doctor": a.doctor_name}
            for a in appts
        ]
    if perm and perm.share_nutrition_progress:
        nut = compute_weekly_analysis(db, rel.mother_id, stage)
        shared["nutrition_progress"] = {"completion_percent": nut["completion_percent"], "completed": nut["total_completed"], "planned": nut["total_planned"]}
    if perm and perm.share_baby_development:
        babies = db.query(BabyProfile).filter(BabyProfile.user_id == rel.mother_id).all()
        shared["babies"] = [{"name": b.name, "date_of_birth": b.date_of_birth.isoformat()} for b in babies]

    db.add(PartnerAccessLog(relationship_id=rel.id, actor_id=user.id, action="viewed_shared_dashboard", resource="partner_dashboard"))
    db.commit()
    return shared


# ==============================================================================
# GEMINI AI ORCHESTRATOR & VOICE
# ==============================================================================
class AIChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: Optional[str] = None
    language: Optional[str] = None


@router.post("/ai/chat")
def ai_chat(payload: AIChatRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    stage = get_current_stage(db, user.id)
    lang = payload.language or user.preferred_language or "en"
    conv = None
    if payload.conversation_id:
        conv = db.query(AIConversation).filter(AIConversation.id == payload.conversation_id, AIConversation.user_id == user.id).first()
    if not conv:
        conv = AIConversation(user_id=user.id, stage=stage, title=payload.message[:60], language=lang)
        db.add(conv)
        db.flush()

    db.add(AIMessage(conversation_id=conv.id, user_id=user.id, role="user", content=payload.message))
    db.commit()

    res = run_ai_orchestrator(db, user=user, message=payload.message, language=lang, conversation_id=conv.id)
    db.add(
        AIMessage(
            conversation_id=conv.id,
            user_id=user.id,
            role="assistant",
            content=res["reply"],
            tool_calls=res["tool_calls"],
            safety_flags=res["safety_flags"],
        )
    )
    db.commit()
    return {"conversation_id": conv.id, **res}


@router.get("/ai/conversations")
def list_conversations(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    convs = db.query(AIConversation).filter(AIConversation.user_id == user.id).order_by(AIConversation.created_at.desc()).limit(20).all()
    return [
        {"id": c.id, "title": c.title, "stage": c.stage, "language": c.language, "created_at": c.created_at.isoformat()}
        for c in convs
    ]


@router.get("/ai/conversations/{conv_id}/messages")
def get_conversation_messages(conv_id: str, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = db.query(AIConversation).filter(AIConversation.id == conv_id, AIConversation.user_id == user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    msgs = db.query(AIMessage).filter(AIMessage.conversation_id == conv.id).order_by(AIMessage.created_at.asc()).all()
    return [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "tool_calls": m.tool_calls,
            "safety_flags": m.safety_flags,
            "created_at": m.created_at.isoformat(),
        }
        for m in msgs
    ]


@router.post("/ai/document/analyze")
def ai_analyze_document(payload: dict, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    doc_id = payload.get("document_id")
    question = payload.get("question", "Summarize this medical document clearly.")
    doc = db.query(MedicalDocument).filter(MedicalDocument.id == doc_id, MedicalDocument.user_id == user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    ext = db.query(DocumentExtraction).filter(DocumentExtraction.document_id == doc.id, DocumentExtraction.user_id == user.id).first()
    if not ext or not (ext.extracted_text or ext.summary):
        return {
            "summary": "This document is unreadable or has no extracted text yet. Please verify the original file with your doctor.",
            "extraction_status": doc.extraction_status,
        }
    return {
        "document_title": doc.title,
        "extraction_status": doc.extraction_status,
        "summary": ext.summary,
        "key_fields": ext.key_fields,
        "confidence_note": ext.confidence_note,
        "question_answered": question,
    }


@router.post("/ai/voice/transcribe")
def voice_transcribe_info(payload: dict):
    """Hook for cloud STT (Whisper / Google Speech). Browser Web Speech API runs client-side with user review."""
    return {
        "status": "browser_web_speech_recommended",
        "text": payload.get("transcript", ""),
        "note": "Please review and confirm transcribed speech before saving as a health record. Server-side STT requires an external speech API key.",
    }
