"""Appointments, Smart Follow-up Gap Analysis, Medical Document Vault, Consultations & Doctor-Ready PDF."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.document_processing.processor import (
    delete_private_file,
    extract_document_content,
    generate_doctor_summary_pdf,
    read_private_file,
    save_private_file,
    validate_upload,
)
from app.models.models import (
    Appointment,
    BabyProfile,
    Consultation,
    DocumentExtraction,
    FollowupTask,
    HealthMeasurement,
    MedicalDocument,
    SymptomAssessment,
    SymptomRecord,
    UserPreference,
    UserProfile,
)
from app.notifications.fcm import create_notification
from app.nutrition.engine import compute_weekly_analysis
from app.services.timeline_service import get_current_stage, record_timeline_event

router = APIRouter(tags=["Health Support & Medical Records"])


class AppointmentRequest(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    patient_type: str = Field(default="mother", pattern="^(mother|baby)$")
    baby_id: Optional[str] = None
    appointment_type: str = "checkup"
    scheduled_date: date
    scheduled_time: Optional[str] = None
    doctor_name: Optional[str] = None
    hospital: Optional[str] = None
    notes: Optional[str] = None


class RescheduleRequest(BaseModel):
    scheduled_date: date
    scheduled_time: Optional[str] = None


class ConsultationRequest(BaseModel):
    doctor_name: str = Field(min_length=2, max_length=160)
    hospital: Optional[str] = None
    consultation_date: date
    consultation_time: Optional[str] = None
    purpose: Optional[str] = None
    notes: Optional[str] = None
    document_id: Optional[str] = None
    follow_up_date: Optional[date] = None
    voice_note_transcript: Optional[str] = None


@router.post("/appointments")
def create_appointment(payload: AppointmentRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    a = Appointment(
        user_id=user.id,
        patient_type=payload.patient_type,
        baby_id=payload.baby_id,
        title=payload.title,
        appointment_type=payload.appointment_type,
        scheduled_date=payload.scheduled_date,
        scheduled_time=payload.scheduled_time,
        doctor_name=payload.doctor_name,
        hospital=payload.hospital,
        notes=payload.notes,
    )
    db.add(a)
    db.flush()

    create_notification(
        db,
        user_id=user.id,
        notification_type="appointment",
        title=f"Appointment Reminder: {a.title}",
        body=f"Scheduled for {a.scheduled_date.isoformat()}{f' at {a.scheduled_time}' if a.scheduled_time else ''}. Did you attend?",
        action_options=[
            {"key": "attended", "label": "Attended"},
            {"key": "missed", "label": "Missed"},
            {"key": "reschedule", "label": "Reschedule"},
        ],
        related_entity_type="appointment",
        related_entity_id=a.id,
    )
    record_timeline_event(
        db,
        user_id=user.id,
        subject_type=payload.patient_type,
        baby_id=payload.baby_id,
        event_type="appointment_scheduled",
        title=f"Scheduled: {a.title}",
        description=f"Date: {a.scheduled_date.isoformat()} | Dr. {a.doctor_name or 'TBD'}",
        related_record_id=a.id,
    )
    db.commit()
    return {"id": a.id, "status": a.status}


@router.get("/appointments")
def list_appointments(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Appointment).filter(Appointment.user_id == user.id).order_by(Appointment.scheduled_date.asc()).all()
    return [
        {
            "id": a.id,
            "title": a.title,
            "patient_type": a.patient_type,
            "appointment_type": a.appointment_type,
            "scheduled_date": a.scheduled_date.isoformat(),
            "scheduled_time": a.scheduled_time,
            "doctor_name": a.doctor_name,
            "hospital": a.hospital,
            "status": a.status,
            "notes": a.notes,
            "attached_document_id": a.attached_document_id,
        }
        for a in rows
    ]


@router.put("/appointments/{appt_id}")
def update_appointment(appt_id: str, payload: AppointmentRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    a = db.query(Appointment).filter(Appointment.id == appt_id, Appointment.user_id == user.id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Appointment not found")
    a.title = payload.title
    a.scheduled_date = payload.scheduled_date
    a.scheduled_time = payload.scheduled_time
    a.doctor_name = payload.doctor_name
    a.hospital = payload.hospital
    a.notes = payload.notes
    db.commit()
    return {"id": a.id, "status": a.status}


@router.post("/appointments/{appt_id}/complete")
def complete_appointment(appt_id: str, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    a = db.query(Appointment).filter(Appointment.id == appt_id, Appointment.user_id == user.id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Appointment not found")
    a.status = "completed"
    db.query(FollowupTask).filter(FollowupTask.appointment_id == a.id).update({"status": "completed"})
    record_timeline_event(
        db,
        user_id=user.id,
        event_type="appointment_completed",
        title=f"Completed appointment: {a.title}",
        related_record_id=a.id,
    )
    db.commit()
    return {"id": a.id, "status": a.status}


@router.post("/appointments/{appt_id}/missed")
def mark_appointment_missed(appt_id: str, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    a = db.query(Appointment).filter(Appointment.id == appt_id, Appointment.user_id == user.id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Appointment not found")
    a.status = "missed"
    task = FollowupTask(
        user_id=user.id,
        appointment_id=a.id,
        title=f"Follow up missed: {a.title}",
        description=f"Appointment scheduled on {a.scheduled_date.isoformat()} was missed. Please reschedule with your care provider.",
        due_date=date.today() + timedelta(days=2),
        priority="high",
        source_event="appointment_missed",
    )
    db.add(task)
    db.flush()
    record_timeline_event(
        db,
        user_id=user.id,
        event_type="appointment_missed",
        title=f"Missed appointment: {a.title}",
        description="High-priority follow-up task created.",
        related_record_id=a.id,
    )
    db.commit()
    return {"id": a.id, "status": a.status, "followup_task_id": task.id}


@router.post("/appointments/{appt_id}/reschedule")
def reschedule_appointment(appt_id: str, payload: RescheduleRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    a = db.query(Appointment).filter(Appointment.id == appt_id, Appointment.user_id == user.id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Appointment not found")
    a.scheduled_date = payload.scheduled_date
    a.scheduled_time = payload.scheduled_time
    a.status = "upcoming"
    db.query(FollowupTask).filter(FollowupTask.appointment_id == a.id).update({"status": "completed"})
    record_timeline_event(
        db,
        user_id=user.id,
        event_type="appointment_rescheduled",
        title=f"Rescheduled: {a.title} → {payload.scheduled_date.isoformat()}",
        related_record_id=a.id,
    )
    db.commit()
    return {"id": a.id, "status": a.status, "scheduled_date": a.scheduled_date.isoformat()}


@router.get("/followups")
def get_followup_gaps(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    stage = get_current_stage(db, user.id)
    tasks = db.query(FollowupTask).filter(FollowupTask.user_id == user.id).order_by(FollowupTask.created_at.desc()).all()
    docs = db.query(MedicalDocument).filter(MedicalDocument.user_id == user.id).all()
    doc_types = {d.document_type for d in docs}

    recommended_checklist = {
        "pre_pregnancy": [
            {"type": "lab_report", "label": "Baseline Blood Test / Hemoglobin & Thyroid"},
            {"type": "prescription", "label": "Preconception Consultation / Folic Acid Note"},
        ],
        "pregnancy": [
            {"type": "scan_report", "label": "Antenatal Ultrasound Scan Report"},
            {"type": "lab_report", "label": "Blood Test / GDM Screening Report"},
            {"type": "prescription", "label": "Current Antenatal Prescription"},
        ],
        "postpartum": [
            {"type": "discharge_summary", "label": "Hospital Delivery Discharge Summary"},
            {"type": "vaccination_card", "label": "Baby Immunization Card"},
            {"type": "prescription", "label": "Postpartum Checkup Prescription"},
        ],
    }.get(stage, [])

    checklist = [
        {**item, "status": "uploaded" if item["type"] in doc_types else "missing"}
        for item in recommended_checklist
    ]

    return {
        "tasks": [
            {
                "id": t.id,
                "title": t.title,
                "description": t.description,
                "due_date": t.due_date.isoformat() if t.due_date else None,
                "priority": t.priority,
                "status": t.status,
                "appointment_id": t.appointment_id,
            }
            for t in tasks
        ],
        "document_checklist": checklist,
        "note": "Checklist items are clinician-configurable reference reminders and never replace your doctor's individual care plan.",
    }


@router.post("/medical-documents/upload")
async def upload_medical_document(
    file: UploadFile = File(...),
    title: str = Form(...),
    document_type: str = Form("prescription"),
    uploaded_for: str = Form("mother"),
    document_date: Optional[str] = Form(None),
    user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    content = await file.read()
    mime = file.content_type or "application/octet-stream"
    try:
        validate_upload(mime, len(content))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    backend, path = save_private_file(user.id, file.filename or "document", content, mime)
    ext = extract_document_content(content, mime, file.filename or "document")

    doc_date = None
    if document_date:
        try:
            doc_date = date.fromisoformat(document_date)
        except Exception:
            doc_date = None

    doc = MedicalDocument(
        user_id=user.id,
        title=title.strip(),
        document_type=document_type,
        storage_backend=backend,
        storage_path=path,
        mime_type=mime,
        file_size_bytes=len(content),
        uploaded_for=uploaded_for,
        document_date=doc_date,
        extraction_status=ext["status"],
        metadata_json={"original_filename": file.filename},
    )
    db.add(doc)
    db.flush()

    db.add(
        DocumentExtraction(
            document_id=doc.id,
            user_id=user.id,
            extracted_text=ext["extracted_text"],
            summary=ext["summary"],
            key_fields=ext["key_fields"],
            confidence_note=ext["confidence_note"],
            engine=ext["engine"],
        )
    )
    record_timeline_event(
        db,
        user_id=user.id,
        subject_type=uploaded_for,
        event_type="document_uploaded",
        title=f"Uploaded {document_type.replace('_', ' ')}: {doc.title}",
        description=f"Extraction status: {ext['status']}",
        related_record_id=doc.id,
    )
    db.commit()
    return {
        "id": doc.id,
        "title": doc.title,
        "document_type": doc.document_type,
        "storage_backend": doc.storage_backend,
        "extraction_status": doc.extraction_status,
        "summary": ext["summary"],
        "confidence_note": ext["confidence_note"],
    }


@router.get("/medical-documents")
def list_documents(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    docs = (
        db.query(MedicalDocument)
        .filter(MedicalDocument.user_id == user.id)
        .order_by(MedicalDocument.created_at.desc())
        .all()
    )
    exts = db.query(DocumentExtraction).filter(DocumentExtraction.user_id == user.id).all()
    emap = {e.document_id: e for e in exts}
    return [
        {
            "id": d.id,
            "title": d.title,
            "document_type": d.document_type,
            "uploaded_for": d.uploaded_for,
            "document_date": d.document_date.isoformat() if d.document_date else None,
            "mime_type": d.mime_type,
            "file_size_bytes": d.file_size_bytes,
            "extraction_status": d.extraction_status,
            "verification_status": d.verification_status,
            "created_at": d.created_at.isoformat(),
            "summary": emap[d.id].summary if d.id in emap else None,
            "confidence_note": emap[d.id].confidence_note if d.id in emap else None,
            "key_fields": emap[d.id].key_fields if d.id in emap else {},
        }
        for d in docs
    ]


@router.get("/medical-documents/{doc_id}")
def get_document(doc_id: str, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    d = db.query(MedicalDocument).filter(MedicalDocument.id == doc_id, MedicalDocument.user_id == user.id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Document not found")
    ext = db.query(DocumentExtraction).filter(DocumentExtraction.document_id == d.id, DocumentExtraction.user_id == user.id).first()
    return {
        "id": d.id,
        "title": d.title,
        "document_type": d.document_type,
        "extraction_status": d.extraction_status,
        "extracted_text": ext.extracted_text if ext else "",
        "summary": ext.summary if ext else "",
        "key_fields": ext.key_fields if ext else {},
        "confidence_note": ext.confidence_note if ext else "",
    }


@router.get("/medical-documents/{doc_id}/download")
def download_document(doc_id: str, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    d = db.query(MedicalDocument).filter(MedicalDocument.id == doc_id, MedicalDocument.user_id == user.id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Document not found")
    try:
        raw = read_private_file(d.storage_backend, d.storage_path)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Stored file not found")
    filename = (d.metadata_json or {}).get("original_filename", f"{d.title}.bin")
    return Response(content=raw, media_type=d.mime_type, headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.delete("/medical-documents/{doc_id}")
def delete_document(doc_id: str, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    d = db.query(MedicalDocument).filter(MedicalDocument.id == doc_id, MedicalDocument.user_id == user.id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Document not found")
    delete_private_file(d.storage_backend, d.storage_path)
    db.delete(d)
    db.commit()
    return {"deleted": True}


@router.post("/consultations")
def create_consultation(payload: ConsultationRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    c = Consultation(
        user_id=user.id,
        doctor_name=payload.doctor_name,
        hospital=payload.hospital,
        consultation_date=payload.consultation_date,
        consultation_time=payload.consultation_time,
        purpose=payload.purpose,
        notes=payload.notes,
        document_id=payload.document_id,
        follow_up_date=payload.follow_up_date,
        voice_note_transcript=payload.voice_note_transcript,
    )
    db.add(c)
    db.flush()
    record_timeline_event(
        db,
        user_id=user.id,
        event_type="consultation_recorded",
        title=f"Consultation with Dr. {c.doctor_name}",
        description=c.purpose or c.hospital,
        related_record_id=c.id,
    )
    db.commit()
    return {"id": c.id, "voice_note_label": c.voice_note_label}


@router.get("/consultations")
def list_consultations(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Consultation).filter(Consultation.user_id == user.id).order_by(Consultation.consultation_date.desc()).all()
    return [
        {
            "id": c.id,
            "doctor_name": c.doctor_name,
            "hospital": c.hospital,
            "consultation_date": c.consultation_date.isoformat(),
            "consultation_time": c.consultation_time,
            "purpose": c.purpose,
            "notes": c.notes,
            "follow_up_date": c.follow_up_date.isoformat() if c.follow_up_date else None,
            "voice_note_transcript": c.voice_note_transcript,
            "voice_note_label": c.voice_note_label,
        }
        for c in rows
    ]


@router.post("/consultations/{consultation_id}/voice-note")
def save_voice_note(consultation_id: str, payload: dict, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    c = db.query(Consultation).filter(Consultation.id == consultation_id, Consultation.user_id == user.id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Consultation not found")
    c.voice_note_transcript = str(payload.get("transcript", "")).strip()
    record_timeline_event(
        db,
        user_id=user.id,
        event_type="consultation_voice_note",
        title=f"Patient voice note saved (Dr. {c.doctor_name})",
        description=c.voice_note_label,
        related_record_id=c.id,
    )
    db.commit()
    return {"saved": True, "label": c.voice_note_label}


def _build_summary_dict(db: Session, user: UserProfile) -> dict:
    stage = get_current_stage(db, user.id)
    pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    syms = db.query(SymptomRecord).filter(SymptomRecord.user_id == user.id).order_by(SymptomRecord.recorded_at.desc()).limit(15).all()
    assessments = {
        a.symptom_record_id: a
        for a in db.query(SymptomAssessment).filter(SymptomAssessment.user_id == user.id).all()
    }
    appts = db.query(Appointment).filter(Appointment.user_id == user.id).order_by(Appointment.scheduled_date.desc()).limit(15).all()
    docs = db.query(MedicalDocument).filter(MedicalDocument.user_id == user.id).order_by(MedicalDocument.created_at.desc()).limit(15).all()
    measurements = db.query(HealthMeasurement).filter(HealthMeasurement.user_id == user.id).order_by(HealthMeasurement.recorded_at.desc()).limit(15).all()
    babies = db.query(BabyProfile).filter(BabyProfile.user_id == user.id).all()
    nutrition = compute_weekly_analysis(db, user.id, stage)
    return {
        "patient": {
            "full_name": user.full_name,
            "stage": stage,
            "city": user.city,
            "blood_group": user.blood_group,
            "previous_conditions": user.previous_conditions or [],
            "dietary_preference": pref.dietary_preference if pref else "vegetarian",
            "food_allergies": pref.food_allergies if pref else [],
        },
        "nutrition": nutrition,
        "measurements": [
            {"type": m.measurement_type, "value": m.value_primary, "secondary": m.value_secondary, "unit": m.unit, "source": m.source, "date": m.recorded_at.isoformat()}
            for m in measurements
        ],
        "symptoms": [
            {
                "symptom_name": s.symptom_name,
                "severity_score": s.severity_score,
                "date": s.recorded_at.isoformat(),
                "concern_level": assessments[s.id].concern_level if s.id in assessments else "informational",
            }
            for s in syms
        ],
        "appointments": [
            {"title": a.title, "scheduled_date": a.scheduled_date.isoformat(), "doctor_name": a.doctor_name, "status": a.status}
            for a in appts
        ],
        "documents": [
            {"title": d.title, "document_type": d.document_type, "document_date": d.document_date.isoformat() if d.document_date else None, "verification_status": d.verification_status}
            for d in docs
        ],
        "babies": [
            {"name": b.name, "date_of_birth": b.date_of_birth.isoformat(), "birth_weight_kg": b.birth_weight_kg}
            for b in babies
        ],
    }


@router.get("/doctor-summary")
def get_doctor_summary(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    return _build_summary_dict(db, user)


@router.get("/doctor-summary/pdf")
def download_doctor_summary_pdf(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    summary = _build_summary_dict(db, user)
    pdf_bytes = generate_doctor_summary_pdf(summary)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="MomNMe_Doctor_Summary.pdf"'},
    )
