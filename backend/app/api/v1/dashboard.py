"""Stage-aware Dashboard Aggregation & Central Health Timeline API."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import (
    Appointment,
    BabyDiaper,
    BabyFeeding,
    BabyGrowth,
    BabyMilestone,
    BabyProfile,
    BabySleep,
    BabyVaccination,
    BreastfeedingLog,
    FollowupTask,
    HealthAlert,
    HealthGoal,
    HealthMeasurement,
    HealthTimelineEvent,
    MedicalDocument,
    MenstrualCycle,
    MotherMood,
    MotherRecovery,
    MotherSleep,
    Notification,
    PostpartumProfile,
    PregnancyProfile,
    SymptomRecord,
    UserProfile,
)
from app.nutrition.engine import compute_weekly_analysis
from app.services.reference_data import get_pregnancy_week_info
from app.services.timeline_service import get_current_stage

router = APIRouter(tags=["Dashboard & Timeline"])


@router.get("/dashboard")
def get_dashboard(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    stage = get_current_stage(db, user.id)
    nutrition = compute_weekly_analysis(db, user.id, stage)
    unread_count = db.query(Notification).filter(Notification.user_id == user.id, Notification.is_read.is_(False)).count()
    alerts = (
        db.query(HealthAlert)
        .filter(HealthAlert.user_id == user.id, HealthAlert.is_dismissed.is_(False))
        .order_by(HealthAlert.created_at.desc())
        .limit(5)
        .all()
    )
    upcoming_appts = (
        db.query(Appointment)
        .filter(Appointment.user_id == user.id, Appointment.status == "upcoming")
        .order_by(Appointment.scheduled_date.asc())
        .limit(5)
        .all()
    )
    missed_appts = db.query(Appointment).filter(Appointment.user_id == user.id, Appointment.status == "missed").count()
    completed_appts = db.query(Appointment).filter(Appointment.user_id == user.id, Appointment.status == "completed").count()
    open_followups = db.query(FollowupTask).filter(FollowupTask.user_id == user.id, FollowupTask.status == "open").count()
    recent_docs = (
        db.query(MedicalDocument)
        .filter(MedicalDocument.user_id == user.id)
        .order_by(MedicalDocument.created_at.desc())
        .limit(3)
        .all()
    )
    recent_events = (
        db.query(HealthTimelineEvent)
        .filter(HealthTimelineEvent.user_id == user.id)
        .order_by(HealthTimelineEvent.event_at.desc())
        .limit(8)
        .all()
    )

    stage_data: dict = {}
    if stage == "pre_pregnancy":
        cycles = (
            db.query(MenstrualCycle)
            .filter(MenstrualCycle.user_id == user.id)
            .order_by(MenstrualCycle.period_start_date.desc())
            .limit(6)
            .all()
        )
        avg_len = (
            round(sum(c.cycle_length_days or 28 for c in cycles) / len(cycles), 1) if cycles else 28.0
        )
        last_lmp = cycles[0].period_start_date if cycles else None
        next_period = (last_lmp + timedelta(days=int(round(avg_len)))) if last_lmp else None
        goals = db.query(HealthGoal).filter(HealthGoal.user_id == user.id, HealthGoal.status == "active").all()
        wellness = (
            db.query(HealthMeasurement)
            .filter(HealthMeasurement.user_id == user.id, HealthMeasurement.measurement_type == "wellness")
            .order_by(HealthMeasurement.recorded_at.desc())
            .first()
        )
        stage_data = {
            "last_period_date": last_lmp.isoformat() if last_lmp else None,
            "avg_cycle_length_days": avg_len,
            "estimated_next_period": next_period.isoformat() if next_period else None,
            "cycle_count": len(cycles),
            "cycle_history": [
                {"start": c.period_start_date.isoformat(), "length": c.cycle_length_days or 28, "flow": c.flow_intensity}
                for c in reversed(cycles)
            ],
            "goals": [
                {"id": g.id, "title": g.title, "category": g.category, "current": g.current_value, "target": g.target_value, "unit": g.unit}
                for g in goals
            ],
            "latest_wellness": (
                {"score": wellness.value_primary, "at": wellness.recorded_at.isoformat(), "details": wellness.metadata_json}
                if wellness
                else None
            ),
        }

    elif stage == "pregnancy":
        preg = db.query(PregnancyProfile).filter(PregnancyProfile.user_id == user.id, PregnancyProfile.is_active.is_(True)).first()
        week = preg.current_week if preg and preg.current_week else 12
        edd = preg.expected_delivery_date if preg else None
        recent_syms = (
            db.query(SymptomRecord)
            .filter(SymptomRecord.user_id == user.id)
            .order_by(SymptomRecord.recorded_at.desc())
            .limit(4)
            .all()
        )
        weights = (
            db.query(HealthMeasurement)
            .filter(HealthMeasurement.user_id == user.id, HealthMeasurement.measurement_type == "weight_kg")
            .order_by(HealthMeasurement.recorded_at.asc())
            .limit(12)
            .all()
        )
        stage_data = {
            "current_week": week,
            "progress_percent": round(min(100, (week / 40) * 100), 1),
            "expected_delivery_date": edd.isoformat() if edd else None,
            "fetus_count": preg.fetus_count if preg else "one",
            "week_info": get_pregnancy_week_info(week),
            "recent_symptoms": [
                {"id": s.id, "name": s.symptom_name, "severity": s.severity_score, "at": s.recorded_at.isoformat()}
                for s in recent_syms
            ],
            "weight_trend": [
                {"date": w.recorded_at.strftime("%d %b"), "weight_kg": w.value_primary}
                for w in weights
            ],
        }

    elif stage == "postpartum":
        post = db.query(PostpartumProfile).filter(PostpartumProfile.user_id == user.id, PostpartumProfile.is_active.is_(True)).first()
        days_pp = (date.today() - post.delivery_date).days if (post and post.delivery_date) else 0
        latest_mood = db.query(MotherMood).filter(MotherMood.user_id == user.id).order_by(MotherMood.recorded_at.desc()).first()
        latest_sleep = db.query(MotherSleep).filter(MotherSleep.user_id == user.id).order_by(MotherSleep.created_at.desc()).first()
        latest_rec = db.query(MotherRecovery).filter(MotherRecovery.user_id == user.id).order_by(MotherRecovery.recorded_at.desc()).first()
        bf_count = db.query(BreastfeedingLog).filter(BreastfeedingLog.user_id == user.id).count()

        babies = db.query(BabyProfile).filter(BabyProfile.user_id == user.id).all()
        baby_summaries = []
        for b in babies:
            age_days = max(0, (date.today() - b.date_of_birth).days)
            latest_g = db.query(BabyGrowth).filter(BabyGrowth.baby_id == b.id).order_by(BabyGrowth.measured_date.desc()).first()
            pending_vax = db.query(BabyVaccination).filter(BabyVaccination.baby_id == b.id, BabyVaccination.status == "pending").order_by(BabyVaccination.recommended_date.asc()).first()
            completed_ms = db.query(BabyMilestone).filter(BabyMilestone.baby_id == b.id, BabyMilestone.status == "completed").count()
            total_ms = db.query(BabyMilestone).filter(BabyMilestone.baby_id == b.id).count()
            feeds_today = db.query(BabyFeeding).filter(BabyFeeding.baby_id == b.id).count()
            naps = db.query(BabySleep).filter(BabySleep.baby_id == b.id).count()
            diapers = db.query(BabyDiaper).filter(BabyDiaper.baby_id == b.id).count()
            baby_summaries.append(
                {
                    "id": b.id,
                    "name": b.name,
                    "date_of_birth": b.date_of_birth.isoformat(),
                    "age_days": age_days,
                    "age_label": f"{age_days // 7}w {age_days % 7}d" if age_days >= 14 else f"{age_days} days",
                    "latest_weight_kg": latest_g.weight_kg if latest_g else b.birth_weight_kg,
                    "next_vaccine": (
                        {"name": pending_vax.vaccine_name, "date": pending_vax.recommended_date.isoformat() if pending_vax.recommended_date else None}
                        if pending_vax
                        else None
                    ),
                    "milestones_completed": completed_ms,
                    "milestones_total": total_ms,
                    "feeding_logs_count": feeds_today,
                    "sleep_logs_count": naps,
                    "diaper_logs_count": diapers,
                }
            )

        stage_data = {
            "days_postpartum": max(0, days_pp),
            "delivery_type": post.delivery_type if post else None,
            "mother": {
                "latest_mood": {"label": latest_mood.mood_label, "score": latest_mood.mood_score} if latest_mood else None,
                "latest_sleep_hours": latest_sleep.duration_hours if latest_sleep else None,
                "latest_recovery": {"bleeding": latest_rec.bleeding_level, "pain": latest_rec.pain_level} if latest_rec else None,
                "breastfeeding_sessions": bf_count,
            },
            "babies": baby_summaries,
        }

    return {
        "user": {
            "name": user.full_name or "Mother",
            "city": user.city,
            "language": user.preferred_language,
        },
        "stage": stage,
        "unread_notifications": unread_count,
        "nutrition": nutrition,
        "stage_data": stage_data,
        "appointments": {
            "upcoming": [
                {
                    "id": a.id,
                    "title": a.title,
                    "type": a.appointment_type,
                    "patient_type": a.patient_type,
                    "scheduled_date": a.scheduled_date.isoformat(),
                    "scheduled_time": a.scheduled_time,
                    "doctor_name": a.doctor_name,
                    "hospital": a.hospital,
                    "status": a.status,
                }
                for a in upcoming_appts
            ],
            "completed_count": completed_appts,
            "missed_count": missed_appts,
            "open_followups": open_followups,
        },
        "alerts": [
            {
                "id": al.id,
                "severity": al.severity,
                "title": al.title,
                "message": al.message,
                "recommended_action": al.recommended_action,
                "source_rule_id": al.source_rule_id,
                "created_at": al.created_at.isoformat(),
            }
            for al in alerts
        ],
        "recent_documents": [
            {
                "id": d.id,
                "title": d.title,
                "type": d.document_type,
                "date": d.document_date.isoformat() if d.document_date else None,
                "extraction_status": d.extraction_status,
            }
            for d in recent_docs
        ],
        "recent_activity": [
            {
                "id": e.id,
                "event_type": e.event_type,
                "subject_type": e.subject_type,
                "stage": e.stage,
                "title": e.title,
                "description": e.description,
                "event_at": e.event_at.isoformat(),
                "source": e.source,
            }
            for e in recent_events
        ],
    }


@router.get("/dashboard/summary")
def get_dashboard_summary(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_dashboard(user, db)


@router.get("/dashboard/alerts")
def get_dashboard_alerts(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    alerts = (
        db.query(HealthAlert)
        .filter(HealthAlert.user_id == user.id, HealthAlert.is_dismissed.is_(False))
        .order_by(HealthAlert.created_at.desc())
        .all()
    )
    return [
        {
            "id": a.id,
            "severity": a.severity,
            "title": a.title,
            "message": a.message,
            "recommended_action": a.recommended_action,
            "source_rule_id": a.source_rule_id,
            "created_at": a.created_at.isoformat(),
        }
        for a in alerts
    ]


@router.get("/dashboard/activity")
def get_dashboard_activity(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    events = (
        db.query(HealthTimelineEvent)
        .filter(HealthTimelineEvent.user_id == user.id)
        .order_by(HealthTimelineEvent.event_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": e.id,
            "event_type": e.event_type,
            "subject_type": e.subject_type,
            "stage": e.stage,
            "title": e.title,
            "description": e.description,
            "event_at": e.event_at.isoformat(),
            "source": e.source,
        }
        for e in events
    ]


@router.get("/timeline")
def get_timeline(
    subject_type: Optional[str] = Query(default=None),
    stage: Optional[str] = Query(default=None),
    event_type: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(HealthTimelineEvent).filter(HealthTimelineEvent.user_id == user.id)
    if subject_type:
        q = q.filter(HealthTimelineEvent.subject_type == subject_type)
    if stage:
        q = q.filter(HealthTimelineEvent.stage == stage)
    if event_type:
        q = q.filter(HealthTimelineEvent.event_type == event_type)
    rows = q.order_by(HealthTimelineEvent.event_at.desc()).limit(limit).all()
    return [
        {
            "id": e.id,
            "subject_type": e.subject_type,
            "baby_id": e.baby_id,
            "stage": e.stage,
            "event_type": e.event_type,
            "title": e.title,
            "description": e.description,
            "event_at": e.event_at.isoformat(),
            "source": e.source,
            "related_record_id": e.related_record_id,
        }
        for e in rows
    ]
