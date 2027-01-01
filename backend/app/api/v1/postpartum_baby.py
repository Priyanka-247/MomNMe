"""Postpartum (Mother) & Baby Health APIs (strictly separated) + Parenting & Educational references."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import (
    BabyDiaper,
    BabyFeeding,
    BabyGrowth,
    BabyMilestone,
    BabyProfile,
    BabySleep,
    BabyVaccination,
    BreastfeedingLog,
    HealthAlert,
    MotherMood,
    MotherRecovery,
    MotherSleep,
    UserProfile,
)
from app.services.reference_data import (
    BABY_NAMES_CATALOG,
    DEFAULT_BABY_MILESTONES,
    EPDS_QUESTIONS,
    INDIAN_IMMUNIZATION_SCHEDULE,
    ORIGINAL_STORIES_AND_LULLABIES,
    SAFE_SLEEP_AND_PARENTING_GUIDES,
    WHO_GROWTH_MEDIAN_REF,
    get_pregnancy_week_info,
)
from app.services.timeline_service import record_timeline_event

router = APIRouter(tags=["Postpartum & Baby"])


class BabyCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    date_of_birth: date
    sex: Optional[str] = None
    birth_weight_kg: Optional[float] = None
    birth_length_cm: Optional[float] = None
    head_circumference_cm: Optional[float] = None
    gestational_age_weeks: Optional[float] = None
    birth_notes: Optional[str] = None


def _ensure_baby_owner(db: Session, user_id: str, baby_id: str) -> BabyProfile:
    baby = db.query(BabyProfile).filter(BabyProfile.id == baby_id, BabyProfile.user_id == user_id).first()
    if not baby:
        raise HTTPException(status_code=404, detail="Baby profile not found")
    return baby


# --- Mother Postpartum Logs ---
@router.post("/postpartum/recovery")
def log_recovery(payload: dict, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    row = MotherRecovery(
        user_id=user.id,
        bleeding_level=payload.get("bleeding_level"),
        pain_level=payload.get("pain_level"),
        wound_status=payload.get("wound_status"),
        fatigue_level=payload.get("fatigue_level"),
        fever_reported=bool(payload.get("fever_reported", False)),
        notes=payload.get("notes"),
    )
    db.add(row)
    db.flush()
    if row.bleeding_level == "heavy" or row.fever_reported:
        db.add(
            HealthAlert(
                user_id=user.id,
                stage="postpartum",
                severity="urgent" if row.bleeding_level == "heavy" else "contact_professional",
                title="Postpartum Recovery Warning Sign",
                message=f"Reported bleeding: {row.bleeding_level}, fever: {row.fever_reported}.",
                recommended_action="Please contact your obstetrician promptly; seek urgent hospital care (108) for heavy bleeding or high fever.",
                source_rule_id="POST-URG-001",
                related_record_id=row.id,
            )
        )
    record_timeline_event(
        db,
        user_id=user.id,
        stage="postpartum",
        event_type="postpartum_recovery",
        title=f"Recovery update (pain: {row.pain_level}/10, bleeding: {row.bleeding_level})",
        related_record_id=row.id,
    )
    db.commit()
    return {"id": row.id}


@router.get("/postpartum/recovery")
def list_recovery(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(MotherRecovery).filter(MotherRecovery.user_id == user.id).order_by(MotherRecovery.recorded_at.desc()).limit(30).all()
    return [
        {
            "id": r.id,
            "bleeding_level": r.bleeding_level,
            "pain_level": r.pain_level,
            "wound_status": r.wound_status,
            "fatigue_level": r.fatigue_level,
            "fever_reported": r.fever_reported,
            "notes": r.notes,
            "recorded_at": r.recorded_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/postpartum/mood")
def log_mood(payload: dict, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    distress = bool(payload.get("distress_flag", False)) or (payload.get("epds_score") is not None and int(payload["epds_score"]) >= 13)
    row = MotherMood(
        user_id=user.id,
        mood_label=payload.get("mood_label", "calm"),
        mood_score=int(payload.get("mood_score", 3)),
        stress_level=payload.get("stress_level"),
        energy_level=payload.get("energy_level"),
        needs_support=bool(payload.get("needs_support", False)),
        epds_score=payload.get("epds_score"),
        distress_flag=distress,
        notes=payload.get("notes"),
    )
    db.add(row)
    db.flush()
    record_timeline_event(
        db,
        user_id=user.id,
        stage="postpartum",
        event_type="mood_entry",
        title=f"Mood check-in: {row.mood_label.title()} ({row.mood_score}/5)",
        related_record_id=row.id,
    )
    db.commit()
    return {
        "id": row.id,
        "distress_flag": distress,
        "support_message": (
            "Thank you for checking in. If you are experiencing distress or thoughts of self-harm, please reach out to someone you trust and call India's Tele-MANAS helpline at 14416 (or 108). This app does not diagnose mental health conditions."
            if distress
            else "Check-in saved. Reach out to your doctor or Tele-MANAS (14416) whenever you need emotional support."
        ),
    }


@router.get("/postpartum/mood")
def list_mood(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(MotherMood).filter(MotherMood.user_id == user.id).order_by(MotherMood.recorded_at.asc()).limit(30).all()
    return [
        {
            "id": r.id,
            "mood_label": r.mood_label,
            "mood_score": r.mood_score,
            "stress_level": r.stress_level,
            "energy_level": r.energy_level,
            "epds_score": r.epds_score,
            "distress_flag": r.distress_flag,
            "notes": r.notes,
            "recorded_at": r.recorded_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/postpartum/sleep")
def log_mother_sleep(payload: dict, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    row = MotherSleep(
        user_id=user.id,
        duration_hours=float(payload.get("duration_hours", 6)),
        interruptions=int(payload.get("interruptions", 0)),
        wake_reason=payload.get("wake_reason"),
        quality_score=payload.get("quality_score"),
        fatigue_level=payload.get("fatigue_level"),
    )
    db.add(row)
    db.flush()
    record_timeline_event(
        db,
        user_id=user.id,
        stage="postpartum",
        event_type="mother_sleep",
        title=f"Mother sleep: {row.duration_hours} hrs ({row.interruptions} interruptions)",
        related_record_id=row.id,
    )
    db.commit()
    return {"id": row.id}


@router.get("/postpartum/sleep")
def list_mother_sleep(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(MotherSleep).filter(MotherSleep.user_id == user.id).order_by(MotherSleep.created_at.asc()).limit(30).all()
    return [
        {
            "id": r.id,
            "duration_hours": r.duration_hours,
            "interruptions": r.interruptions,
            "wake_reason": r.wake_reason,
            "quality_score": r.quality_score,
            "fatigue_level": r.fatigue_level,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/postpartum/breastfeeding")
def log_breastfeeding(payload: dict, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    row = BreastfeedingLog(
        user_id=user.id,
        baby_id=payload.get("baby_id"),
        duration_minutes=int(payload.get("duration_minutes", 15)),
        side=payload.get("side", "both"),
        difficulty_notes=payload.get("difficulty_notes"),
        discomfort_reported=bool(payload.get("discomfort_reported", False)),
    )
    db.add(row)
    db.flush()
    record_timeline_event(
        db,
        user_id=user.id,
        stage="postpartum",
        event_type="breastfeeding",
        title=f"Feeding session: {row.duration_minutes} min ({row.side})",
        related_record_id=row.id,
    )
    db.commit()
    return {"id": row.id}


@router.get("/postpartum/breastfeeding")
def list_breastfeeding(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(BreastfeedingLog).filter(BreastfeedingLog.user_id == user.id).order_by(BreastfeedingLog.started_at.desc()).limit(30).all()
    return [
        {
            "id": r.id,
            "duration_minutes": r.duration_minutes,
            "side": r.side,
            "difficulty_notes": r.difficulty_notes,
            "discomfort_reported": r.discomfort_reported,
            "started_at": r.started_at.isoformat(),
        }
        for r in rows
    ]


# --- Baby Profiles & Records ---
@router.post("/babies")
def create_baby(payload: BabyCreateRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    b = BabyProfile(user_id=user.id, **payload.model_dump())
    db.add(b)
    db.flush()
    for v in INDIAN_IMMUNIZATION_SCHEDULE:
        db.add(
            BabyVaccination(
                baby_id=b.id,
                user_id=user.id,
                vaccine_name=v["vaccine_name"],
                recommended_age_label=v["age_label"],
                recommended_date=b.date_of_birth + timedelta(days=v["offset_days"]),
                status="pending",
            )
        )
    for m in DEFAULT_BABY_MILESTONES:
        db.add(
            BabyMilestone(
                baby_id=b.id,
                user_id=user.id,
                category=m["category"],
                milestone_name=m["milestone_name"],
                expected_age_range=m["expected_age_range"],
                status="not_yet",
            )
        )
    record_timeline_event(
        db,
        user_id=user.id,
        subject_type="baby",
        baby_id=b.id,
        stage="postpartum",
        event_type="baby_profile_created",
        title=f"Created baby profile: {b.name}",
        related_record_id=b.id,
    )
    db.commit()
    return {"id": b.id, "name": b.name, "date_of_birth": b.date_of_birth.isoformat()}


@router.get("/babies")
def list_babies(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    babies = db.query(BabyProfile).filter(BabyProfile.user_id == user.id).all()
    result = []
    for b in babies:
        growth = db.query(BabyGrowth).filter(BabyGrowth.baby_id == b.id).order_by(BabyGrowth.measured_date.asc()).all()
        feeds = db.query(BabyFeeding).filter(BabyFeeding.baby_id == b.id).order_by(BabyFeeding.fed_at.desc()).limit(15).all()
        sleeps = db.query(BabySleep).filter(BabySleep.baby_id == b.id).order_by(BabySleep.sleep_start.desc()).limit(15).all()
        diapers = db.query(BabyDiaper).filter(BabyDiaper.baby_id == b.id).order_by(BabyDiaper.logged_at.desc()).limit(15).all()
        vax = db.query(BabyVaccination).filter(BabyVaccination.baby_id == b.id).order_by(BabyVaccination.recommended_date.asc()).all()
        ms = db.query(BabyMilestone).filter(BabyMilestone.baby_id == b.id).all()
        result.append(
            {
                "id": b.id,
                "name": b.name,
                "date_of_birth": b.date_of_birth.isoformat(),
                "sex": b.sex,
                "birth_weight_kg": b.birth_weight_kg,
                "birth_length_cm": b.birth_length_cm,
                "head_circumference_cm": b.head_circumference_cm,
                "gestational_age_weeks": b.gestational_age_weeks,
                "growth": [
                    {"id": g.id, "measured_date": g.measured_date.isoformat(), "weight_kg": g.weight_kg, "length_cm": g.length_cm, "head_circumference_cm": g.head_circumference_cm}
                    for g in growth
                ],
                "who_reference": WHO_GROWTH_MEDIAN_REF,
                "feeding": [
                    {"id": f.id, "feeding_type": f.feeding_type, "duration_minutes": f.duration_minutes, "quantity_ml": f.quantity_ml, "fed_at": f.fed_at.isoformat()}
                    for f in feeds
                ],
                "sleep": [
                    {"id": s.id, "duration_minutes": s.duration_minutes, "sleep_start": s.sleep_start.isoformat(), "notes": s.notes}
                    for s in sleeps
                ],
                "diapers": [
                    {"id": d.id, "diaper_type": d.diaper_type, "stool_observation": d.stool_observation, "logged_at": d.logged_at.isoformat()}
                    for d in diapers
                ],
                "vaccinations": [
                    {
                        "id": v.id,
                        "vaccine_name": v.vaccine_name,
                        "recommended_age_label": v.recommended_age_label,
                        "recommended_date": v.recommended_date.isoformat() if v.recommended_date else None,
                        "completed_date": v.completed_date.isoformat() if v.completed_date else None,
                        "status": v.status,
                    }
                    for v in vax
                ],
                "milestones": [
                    {
                        "id": m.id,
                        "category": m.category,
                        "milestone_name": m.milestone_name,
                        "expected_age_range": m.expected_age_range,
                        "observed_date": m.observed_date.isoformat() if m.observed_date else None,
                        "status": m.status,
                        "parent_notes": m.parent_notes,
                    }
                    for m in ms
                ],
            }
        )
    return result


@router.post("/babies/{baby_id}/growth")
def add_baby_growth(baby_id: str, payload: dict, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    baby = _ensure_baby_owner(db, user.id, baby_id)
    md = date.fromisoformat(payload["measured_date"]) if payload.get("measured_date") else date.today()
    row = BabyGrowth(
        baby_id=baby.id,
        user_id=user.id,
        measured_date=md,
        weight_kg=payload.get("weight_kg"),
        length_cm=payload.get("length_cm"),
        head_circumference_cm=payload.get("head_circumference_cm"),
        notes=payload.get("notes"),
    )
    db.add(row)
    db.flush()
    record_timeline_event(
        db,
        user_id=user.id,
        subject_type="baby",
        baby_id=baby.id,
        stage="postpartum",
        event_type="baby_growth",
        title=f"{baby.name} growth: {row.weight_kg or '—'} kg, {row.length_cm or '—'} cm",
        related_record_id=row.id,
    )
    db.commit()
    return {"id": row.id}


@router.post("/babies/{baby_id}/feeding")
def add_baby_feeding(baby_id: str, payload: dict, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    baby = _ensure_baby_owner(db, user.id, baby_id)
    row = BabyFeeding(
        baby_id=baby.id,
        user_id=user.id,
        feeding_type=payload.get("feeding_type", "breastfeeding"),
        duration_minutes=payload.get("duration_minutes"),
        quantity_ml=payload.get("quantity_ml"),
        notes=payload.get("notes"),
    )
    db.add(row)
    db.flush()
    record_timeline_event(
        db,
        user_id=user.id,
        subject_type="baby",
        baby_id=baby.id,
        stage="postpartum",
        event_type="baby_feeding",
        title=f"{baby.name} feeding ({row.feeding_type})",
        description=f"{row.duration_minutes or ''} min {f'/ {row.quantity_ml} ml' if row.quantity_ml else ''}".strip(),
        related_record_id=row.id,
    )
    db.commit()
    return {"id": row.id}


@router.post("/babies/{baby_id}/sleep")
def add_baby_sleep(baby_id: str, payload: dict, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    baby = _ensure_baby_owner(db, user.id, baby_id)
    row = BabySleep(
        baby_id=baby.id,
        user_id=user.id,
        duration_minutes=int(payload.get("duration_minutes", 60)),
        notes=payload.get("notes"),
    )
    db.add(row)
    db.flush()
    record_timeline_event(
        db,
        user_id=user.id,
        subject_type="baby",
        baby_id=baby.id,
        stage="postpartum",
        event_type="baby_sleep",
        title=f"{baby.name} nap: {row.duration_minutes} min",
        related_record_id=row.id,
    )
    db.commit()
    return {"id": row.id}


@router.post("/babies/{baby_id}/diaper")
def add_baby_diaper(baby_id: str, payload: dict, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    baby = _ensure_baby_owner(db, user.id, baby_id)
    row = BabyDiaper(
        baby_id=baby.id,
        user_id=user.id,
        diaper_type=payload.get("diaper_type", "wet"),
        stool_observation=payload.get("stool_observation"),
        notes=payload.get("notes"),
    )
    db.add(row)
    db.flush()
    record_timeline_event(
        db,
        user_id=user.id,
        subject_type="baby",
        baby_id=baby.id,
        stage="postpartum",
        event_type="baby_diaper",
        title=f"{baby.name} diaper: {row.diaper_type}",
        related_record_id=row.id,
    )
    db.commit()
    return {"id": row.id}


@router.post("/babies/{baby_id}/vaccination")
def update_baby_vaccination(baby_id: str, payload: dict, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    baby = _ensure_baby_owner(db, user.id, baby_id)
    vax_id = payload.get("vaccination_id")
    if vax_id:
        v = db.query(BabyVaccination).filter(BabyVaccination.id == vax_id, BabyVaccination.baby_id == baby.id).first()
        if not v:
            raise HTTPException(status_code=404, detail="Vaccination record not found")
        v.status = payload.get("status", "completed")
        if v.status == "completed":
            v.completed_date = date.fromisoformat(payload["completed_date"]) if payload.get("completed_date") else date.today()
    else:
        v = BabyVaccination(
            baby_id=baby.id,
            user_id=user.id,
            vaccine_name=payload.get("vaccine_name", "Custom Vaccine"),
            recommended_age_label=payload.get("recommended_age_label", "Doctor advised"),
            status=payload.get("status", "completed"),
            completed_date=date.today(),
        )
        db.add(v)
        db.flush()
    record_timeline_event(
        db,
        user_id=user.id,
        subject_type="baby",
        baby_id=baby.id,
        stage="postpartum",
        event_type="vaccination_completed" if v.status == "completed" else "vaccination_updated",
        title=f"{baby.name} vaccine ({v.status}): {v.vaccine_name}",
        related_record_id=v.id,
    )
    db.commit()
    return {"id": v.id, "status": v.status}


@router.post("/babies/{baby_id}/milestones")
def update_baby_milestone(baby_id: str, payload: dict, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    baby = _ensure_baby_owner(db, user.id, baby_id)
    mid = payload.get("milestone_id")
    m = db.query(BabyMilestone).filter(BabyMilestone.id == mid, BabyMilestone.baby_id == baby.id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Milestone not found")
    m.status = payload.get("status", "completed")
    if m.status == "completed":
        m.observed_date = date.fromisoformat(payload["observed_date"]) if payload.get("observed_date") else date.today()
    m.parent_notes = payload.get("parent_notes")
    record_timeline_event(
        db,
        user_id=user.id,
        subject_type="baby",
        baby_id=baby.id,
        stage="postpartum",
        event_type="baby_milestone",
        title=f"{baby.name} milestone: {m.milestone_name} ({m.status})",
        related_record_id=m.id,
    )
    db.commit()
    return {"id": m.id, "status": m.status}


# --- Educational & Parenting References ---
@router.get("/reference/baby-names")
def get_baby_names(origin: Optional[str] = Query(default=None), gender: Optional[str] = Query(default=None), starts_with: Optional[str] = Query(default=None)):
    items = BABY_NAMES_CATALOG
    if origin:
        items = [i for i in items if i["origin"].lower() == origin.lower()]
    if gender:
        items = [i for i in items if i["gender"].lower() == gender.lower()]
    if starts_with:
        items = [i for i in items if i["name"].lower().startswith(starts_with.lower())]
    return {
        "names": items,
        "note": "Suggestions only; cultural and linguistic meanings are provided as helpful inspiration.",
    }


@router.get("/reference/stories")
def get_stories():
    return {"items": ORIGINAL_STORIES_AND_LULLABIES, "note": "Original soothing content — does not treat infant sleep disorders."}


@router.get("/reference/guides")
def get_guides():
    return {"guides": SAFE_SLEEP_AND_PARENTING_GUIDES}


@router.get("/reference/epds")
def get_epds():
    return {
        "questions": EPDS_QUESTIONS,
        "disclaimer": "Screening tool for awareness only — not a medical diagnosis. For immediate emotional distress in India call Tele-MANAS at 14416.",
    }


@router.get("/reference/pregnancy-week/{week}")
def get_preg_week(week: int):
    return get_pregnancy_week_info(week)


@router.post("/reference/cry-guidance")
def cry_guidance(payload: dict):
    duration = int(payload.get("duration_minutes", 15))
    fed_recently = bool(payload.get("fed_recently", False))
    diaper_changed = bool(payload.get("diaper_changed", False))
    fever_or_unwell = bool(payload.get("fever_or_unwell", False))
    checklist = []
    if not fed_recently:
        checklist.append("Check hunger cues or when baby last fed.")
    if not diaper_changed:
        checklist.append("Check for a wet or soiled diaper.")
    checklist.append("Check room comfort, clothing layers, burping, or need for calm soothing.")
    if fever_or_unwell or duration >= 120:
        level = "contact_pediatrician"
        msg = "If crying is inconsolable, unusually high-pitched, lasts a long time, or comes with fever/poor feeding/vomiting, contact your pediatrician promptly."
    else:
        level = "observe"
        msg = "Crying can have many normal causes. This checklist is observational only and cannot diagnose hunger, pain, or illness."
    return {"guidance_level": level, "message": msg, "checklist": checklist}
