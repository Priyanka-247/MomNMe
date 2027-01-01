"""Profile, 3-step Basic Info onboarding, Stage selection, Stage transition, DPDP export & deletion."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import (
    Appointment,
    BabyProfile,
    BabyMilestone,
    BabyVaccination,
    EmergencyContact,
    MaternalStage,
    MenstrualCycle,
    Notification,
    PostpartumProfile,
    PregnancyProfile,
    SymptomRecord,
    UserPreference,
    UserProfile,
)
from app.notifications.fcm import create_notification
from app.nutrition.engine import ensure_nutrition_goals, generate_weekly_plan
from app.services.reference_data import DEFAULT_BABY_MILESTONES, INDIAN_IMMUNIZATION_SCHEDULE
from app.services.timeline_service import get_current_stage, record_timeline_event

router = APIRouter(prefix="/profile", tags=["Profile & Onboarding"])


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    date_of_birth: Optional[date] = None
    city: Optional[str] = None
    state: Optional[str] = None
    preferred_language: Optional[str] = Field(default=None, pattern="^(en|ta)$")
    blood_group: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    previous_conditions: Optional[list[str]] = None
    current_medicines: Optional[list[str]] = None
    dietary_preference: Optional[str] = None
    food_allergies: Optional[list[str]] = None
    disliked_foods: Optional[list[str]] = None
    preferred_foods: Optional[list[str]] = None
    medical_dietary_restrictions: Optional[str] = None
    doctor_prescribed_diet: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    emergency_contact_relation: Optional[str] = None


class OnboardingRequest(BaseModel):
    profile: ProfileUpdateRequest
    stage: str = Field(pattern="^(pre_pregnancy|pregnancy|postpartum)$")
    # Before pregnancy
    lmp_date: Optional[date] = None
    avg_cycle_length: Optional[int] = 28
    cycle_regularity: Optional[str] = "regular"
    reproductive_concerns: Optional[str] = None
    # During pregnancy
    current_week: Optional[int] = Field(default=None, ge=1, le=44)
    fetus_count: Optional[str] = "one"
    expected_delivery_date: Optional[date] = None
    # After pregnancy
    delivery_date: Optional[date] = None
    delivery_type: Optional[str] = "vaginal"
    baby_count: Optional[int] = 1
    babies: Optional[list[dict]] = None
    delivery_complications: Optional[str] = None


class StageTransitionRequest(BaseModel):
    new_stage: str = Field(pattern="^(pre_pregnancy|pregnancy|postpartum)$")
    transition_notes: Optional[str] = None
    delivery_date: Optional[date] = None
    delivery_type: Optional[str] = None
    lmp_date: Optional[date] = None
    current_week: Optional[int] = None
    expected_delivery_date: Optional[date] = None
    baby_name: Optional[str] = None


def _apply_profile_fields(db: Session, user: UserProfile, req: ProfileUpdateRequest):
    for field in ("full_name", "date_of_birth", "city", "state", "preferred_language", "blood_group", "height_cm", "weight_kg", "previous_conditions", "current_medicines"):
        val = getattr(req, field, None)
        if val is not None:
            setattr(user, field, val)

    pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    if not pref:
        pref = UserPreference(user_id=user.id)
        db.add(pref)
    if req.preferred_language is not None:
        pref.language = req.preferred_language
    for field in ("dietary_preference", "food_allergies", "disliked_foods", "preferred_foods", "medical_dietary_restrictions", "doctor_prescribed_diet"):
        val = getattr(req, field, None)
        if val is not None:
            setattr(pref, field, val)

    if req.emergency_contact_name and req.emergency_contact_phone:
        ec = db.query(EmergencyContact).filter(EmergencyContact.user_id == user.id, EmergencyContact.is_primary.is_(True)).first()
        if ec:
            ec.name = req.emergency_contact_name
            ec.phone = req.emergency_contact_phone
            ec.relationship = req.emergency_contact_relation or "Family"
        else:
            db.add(
                EmergencyContact(
                    user_id=user.id,
                    name=req.emergency_contact_name,
                    phone=req.emergency_contact_phone,
                    relationship=req.emergency_contact_relation or "Family",
                    is_primary=True,
                )
            )


def _seed_baby_defaults(db: Session, user_id: str, baby: BabyProfile):
    for v in INDIAN_IMMUNIZATION_SCHEDULE:
        rec_date = baby.date_of_birth + timedelta(days=v["offset_days"])
        db.add(
            BabyVaccination(
                baby_id=baby.id,
                user_id=user_id,
                vaccine_name=v["vaccine_name"],
                recommended_age_label=v["age_label"],
                recommended_date=rec_date,
                status="pending",
            )
        )
    for m in DEFAULT_BABY_MILESTONES:
        db.add(
            BabyMilestone(
                baby_id=baby.id,
                user_id=user_id,
                category=m["category"],
                milestone_name=m["milestone_name"],
                expected_age_range=m["expected_age_range"],
                status="not_yet",
            )
        )


def _compute_preg_week_and_edd(lmp: Optional[date], edd: Optional[date], week: Optional[int]) -> tuple[Optional[int], Optional[date]]:
    today = date.today()
    if lmp and not edd:
        edd = lmp + timedelta(days=280)
    if lmp and not week:
        days = (today - lmp).days
        week = max(1, min(42, days // 7))
    elif edd and not week:
        remaining = (edd - today).days
        week = max(1, min(42, (280 - remaining) // 7))
    elif week and not edd:
        edd = today + timedelta(days=(40 - week) * 7)
    return week, edd


@router.get("")
def get_profile(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    ec = db.query(EmergencyContact).filter(EmergencyContact.user_id == user.id, EmergencyContact.is_primary.is_(True)).first()
    stage = get_current_stage(db, user.id)
    stage_history = (
        db.query(MaternalStage)
        .filter(MaternalStage.user_id == user.id)
        .order_by(MaternalStage.started_at.desc())
        .all()
    )
    preg = db.query(PregnancyProfile).filter(PregnancyProfile.user_id == user.id, PregnancyProfile.is_active.is_(True)).first()
    post = db.query(PostpartumProfile).filter(PostpartumProfile.user_id == user.id, PostpartumProfile.is_active.is_(True)).first()
    return {
        "id": user.id,
        "email": user.email,
        "phone": user.phone,
        "full_name": user.full_name,
        "date_of_birth": user.date_of_birth.isoformat() if user.date_of_birth else None,
        "city": user.city,
        "state": user.state,
        "preferred_language": user.preferred_language,
        "role": user.role,
        "blood_group": user.blood_group,
        "height_cm": user.height_cm,
        "weight_kg": user.weight_kg,
        "previous_conditions": user.previous_conditions or [],
        "current_medicines": user.current_medicines or [],
        "onboarding_completed": user.onboarding_completed,
        "current_stage": stage,
        "stage_history": [
            {"id": s.id, "stage": s.stage, "is_current": s.is_current, "started_at": s.started_at.isoformat(), "ended_at": s.ended_at.isoformat() if s.ended_at else None}
            for s in stage_history
        ],
        "preferences": {
            "dietary_preference": pref.dietary_preference if pref else "vegetarian",
            "food_allergies": pref.food_allergies if pref else [],
            "disliked_foods": pref.disliked_foods if pref else [],
            "preferred_foods": pref.preferred_foods if pref else [],
            "medical_dietary_restrictions": pref.medical_dietary_restrictions if pref else None,
            "doctor_prescribed_diet": pref.doctor_prescribed_diet if pref else None,
            "voice_enabled": pref.voice_enabled if pref else True,
        },
        "emergency_contact": (
            {"name": ec.name, "phone": ec.phone, "relationship": ec.relationship} if ec else None
        ),
        "pregnancy_profile": (
            {
                "lmp_date": preg.lmp_date.isoformat() if preg.lmp_date else None,
                "expected_delivery_date": preg.expected_delivery_date.isoformat() if preg.expected_delivery_date else None,
                "current_week": preg.current_week,
                "fetus_count": preg.fetus_count,
            }
            if preg
            else None
        ),
        "postpartum_profile": (
            {
                "delivery_date": post.delivery_date.isoformat() if post.delivery_date else None,
                "delivery_type": post.delivery_type,
                "baby_count": post.baby_count,
                "is_breastfeeding": post.is_breastfeeding,
            }
            if post
            else None
        ),
    }


@router.put("")
def update_profile(payload: ProfileUpdateRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    _apply_profile_fields(db, user, payload)
    db.commit()
    return get_profile(user, db)


@router.post("/onboarding")
def complete_onboarding(payload: OnboardingRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    _apply_profile_fields(db, user, payload.profile)

    # Close any existing current stage while preserving history
    db.query(MaternalStage).filter(MaternalStage.user_id == user.id, MaternalStage.is_current.is_(True)).update(
        {"is_current": False, "ended_at": datetime.now(timezone.utc)}
    )
    mstage = MaternalStage(user_id=user.id, stage=payload.stage, is_current=True)
    db.add(mstage)
    db.flush()

    if payload.stage == "pre_pregnancy":
        if payload.lmp_date:
            db.add(
                MenstrualCycle(
                    user_id=user.id,
                    period_start_date=payload.lmp_date,
                    cycle_length_days=payload.avg_cycle_length or 28,
                    cycle_regularity=payload.cycle_regularity or "regular",
                    notes=payload.reproductive_concerns,
                )
            )
        record_timeline_event(
            db,
            user_id=user.id,
            stage="pre_pregnancy",
            event_type="stage_started",
            title="Started Before Pregnancy Care journey",
            description="Onboarding completed.",
        )

    elif payload.stage == "pregnancy":
        wk, edd = _compute_preg_week_and_edd(payload.lmp_date, payload.expected_delivery_date, payload.current_week)
        db.query(PregnancyProfile).filter(PregnancyProfile.user_id == user.id).update({"is_active": False})
        preg = PregnancyProfile(
            user_id=user.id,
            stage_id=mstage.id,
            lmp_date=payload.lmp_date,
            expected_delivery_date=edd,
            current_week=wk or 12,
            fetus_count=payload.fetus_count or "one",
        )
        db.add(preg)
        db.flush()
        record_timeline_event(
            db,
            user_id=user.id,
            stage="pregnancy",
            event_type="pregnancy_milestone",
            title=f"Pregnancy Care journey started (Week {preg.current_week})",
            description=f"Estimated due date: {edd.isoformat() if edd else 'Not set'}",
            related_record_id=preg.id,
        )

    elif payload.stage == "postpartum":
        dob = payload.delivery_date or date.today()
        db.query(PostpartumProfile).filter(PostpartumProfile.user_id == user.id).update({"is_active": False})
        post = PostpartumProfile(
            user_id=user.id,
            stage_id=mstage.id,
            delivery_date=dob,
            delivery_type=payload.delivery_type or "vaginal",
            baby_count=payload.baby_count or 1,
            recovery_concerns=payload.delivery_complications,
        )
        db.add(post)
        db.flush()
        baby_list = payload.babies or [{"name": "Baby" if (payload.baby_count or 1) == 1 else "Baby 1", "date_of_birth": dob.isoformat()}]
        for binfo in baby_list:
            bdob = date.fromisoformat(binfo["date_of_birth"]) if binfo.get("date_of_birth") else dob
            baby = BabyProfile(
                user_id=user.id,
                name=binfo.get("name") or "Baby",
                date_of_birth=bdob,
                birth_weight_kg=binfo.get("birth_weight_kg"),
                sex=binfo.get("sex"),
            )
            db.add(baby)
            db.flush()
            _seed_baby_defaults(db, user.id, baby)
        record_timeline_event(
            db,
            user_id=user.id,
            stage="postpartum",
            event_type="stage_started",
            title="Started Postpartum & Newborn Care journey",
            description=f"Delivery type: {post.delivery_type}",
            related_record_id=post.id,
        )

    user.onboarding_completed = True
    user.onboarding_step = 4
    db.commit()

    # Initialize nutrition goals & regional meal plan automatically
    ensure_nutrition_goals(db, user.id, payload.stage)
    plan = generate_weekly_plan(db, user_id=user.id, stage=payload.stage, region=user.state or user.city or "Tamil Nadu")

    # Seed one welcoming interactive food reminder so users can immediately experience interactive notifications
    from app.models.models import FoodLog

    first_log = (
        db.query(FoodLog)
        .filter(FoodLog.user_id == user.id, FoodLog.status == "planned")
        .order_by(FoodLog.log_date.asc())
        .first()
    )
    if first_log:
        create_notification(
            db,
            user_id=user.id,
            notification_type="food",
            title=f"Food Reminder: {first_log.food_name}",
            body=f"Time for your planned nutritious meal ({first_log.portion_label or '1 serving'}). Did you eat it?",
            action_options=[
                {"key": "completed", "label": "Completed"},
                {"key": "missed", "label": "Missed"},
                {"key": "later", "label": "Later"},
            ],
            related_entity_type="food_log",
            related_entity_id=first_log.id,
        )
        db.commit()

    return {"completed": True, "stage": payload.stage, "meal_plan_id": plan.id, "profile": get_profile(user, db)}


@router.put("/stage")
def switch_stage(payload: StageTransitionRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    """Transition maternal stage while preserving ALL historical records."""
    old_stage = get_current_stage(db, user.id)
    now = datetime.now(timezone.utc)
    db.query(MaternalStage).filter(MaternalStage.user_id == user.id, MaternalStage.is_current.is_(True)).update(
        {"is_current": False, "ended_at": now}
    )
    new_stage_row = MaternalStage(
        user_id=user.id,
        stage=payload.new_stage,
        is_current=True,
        transition_notes=payload.transition_notes or f"Transitioned from {old_stage} to {payload.new_stage}",
    )
    db.add(new_stage_row)
    db.flush()

    if payload.new_stage == "pregnancy":
        wk, edd = _compute_preg_week_and_edd(payload.lmp_date, payload.expected_delivery_date, payload.current_week)
        db.query(PregnancyProfile).filter(PregnancyProfile.user_id == user.id).update({"is_active": False})
        db.add(
            PregnancyProfile(
                user_id=user.id,
                stage_id=new_stage_row.id,
                lmp_date=payload.lmp_date,
                expected_delivery_date=edd,
                current_week=wk or 12,
            )
        )
    elif payload.new_stage == "postpartum":
        dob = payload.delivery_date or date.today()
        db.query(PostpartumProfile).filter(PostpartumProfile.user_id == user.id).update({"is_active": False})
        db.add(
            PostpartumProfile(
                user_id=user.id,
                stage_id=new_stage_row.id,
                delivery_date=dob,
                delivery_type=payload.delivery_type or "vaginal",
            )
        )
        existing_baby = db.query(BabyProfile).filter(BabyProfile.user_id == user.id).first()
        if not existing_baby:
            baby = BabyProfile(user_id=user.id, name=payload.baby_name or "Little Star", date_of_birth=dob)
            db.add(baby)
            db.flush()
            _seed_baby_defaults(db, user.id, baby)

    record_timeline_event(
        db,
        user_id=user.id,
        stage=payload.new_stage,
        event_type="stage_transition",
        title=f"Stage changed: {old_stage.replace('_', ' ').title()} → {payload.new_stage.replace('_', ' ').title()}",
        description="All previous stage health records were preserved.",
    )
    db.commit()

    ensure_nutrition_goals(db, user.id, payload.new_stage)
    generate_weekly_plan(db, user_id=user.id, stage=payload.new_stage, region=user.state or "Tamil Nadu", force_regenerate=True)
    return {"previous_stage": old_stage, "current_stage": payload.new_stage, "history_preserved": True}


@router.get("/export")
def export_user_data(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    """DPDP-aligned personal health data export."""
    symptoms = db.query(SymptomRecord).filter(SymptomRecord.user_id == user.id).all()
    appts = db.query(Appointment).filter(Appointment.user_id == user.id).all()
    babies = db.query(BabyProfile).filter(BabyProfile.user_id == user.id).all()
    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "profile": get_profile(user, db),
        "symptoms": [{"name": s.symptom_name, "severity": s.severity_score, "at": s.recorded_at.isoformat()} for s in symptoms],
        "appointments": [{"title": a.title, "date": a.scheduled_date.isoformat(), "status": a.status} for a in appts],
        "babies": [{"name": b.name, "dob": b.date_of_birth.isoformat()} for b in babies],
    }


@router.delete("/account")
def delete_account(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    user.deleted_at = datetime.now(timezone.utc)
    user.email = f"deleted_{user.id[:8]}@momnme.local"
    db.commit()
    return {"deleted": True, "message": "Your account has been scheduled for deletion."}
