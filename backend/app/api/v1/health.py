"""Health monitoring API: Symptoms (+ deterministic warning engine), Measurements, Menstrual cycles & Goals."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import (
    HealthAlert,
    HealthGoal,
    HealthMeasurement,
    MenstrualCycle,
    SymptomAssessment,
    SymptomRecord,
    UserProfile,
)
from app.notifications.fcm import create_notification
from app.rules.warning_engine import evaluate_symptom
from app.services.timeline_service import get_current_stage, record_timeline_event

router = APIRouter(tags=["Symptoms & Health Monitoring"])


class SymptomCreateRequest(BaseModel):
    symptom_name: str = Field(min_length=2, max_length=120)
    severity_score: int = Field(ge=1, le=5)
    duration_hours: Optional[float] = None
    frequency: Optional[str] = None
    input_mode: str = Field(default="form", pattern="^(form|text|voice|ai_confirmed)$")
    notes: Optional[str] = None


class MeasurementRequest(BaseModel):
    measurement_type: str
    value_primary: float
    value_secondary: Optional[float] = None
    unit: Optional[str] = None
    source: str = Field(default="user_entered", pattern="^(user_entered|clinician_confirmed|device)$")
    metadata: Optional[dict] = None


class MenstrualCycleRequest(BaseModel):
    period_start_date: date
    period_end_date: Optional[date] = None
    cycle_length_days: Optional[int] = Field(default=None, ge=15, le=90)
    flow_intensity: Optional[str] = "medium"
    cycle_regularity: Optional[str] = "regular"
    symptoms: Optional[list[str]] = None
    notes: Optional[str] = None


class GoalCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    category: str = "nutrition"
    target_value: Optional[float] = None
    current_value: float = 0
    unit: Optional[str] = None


@router.post("/symptoms")
def create_symptom(payload: SymptomCreateRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    stage = get_current_stage(db, user.id)
    prev = (
        db.query(SymptomRecord)
        .filter(SymptomRecord.user_id == user.id)
        .order_by(SymptomRecord.recorded_at.desc())
        .limit(20)
        .all()
    )
    prev_dicts = [{"symptom_name": p.symptom_name, "severity_score": p.severity_score} for p in prev]

    rec = SymptomRecord(
        user_id=user.id,
        stage=stage,
        symptom_name=payload.symptom_name.strip(),
        severity_score=payload.severity_score,
        duration_hours=payload.duration_hours,
        frequency=payload.frequency,
        input_mode=payload.input_mode,
        notes=payload.notes,
    )
    db.add(rec)
    db.flush()

    ev = evaluate_symptom(
        stage=stage,
        symptom_name=rec.symptom_name,
        severity_score=rec.severity_score,
        duration_hours=rec.duration_hours,
        notes=rec.notes,
        previous_records=prev_dicts,
    )
    assessment = SymptomAssessment(
        user_id=user.id,
        symptom_record_id=rec.id,
        matched_rule_id=ev["matched_rule_id"],
        rule_version=ev["rule_version"],
        concern_level=ev["concern_level"],
        historical_pattern=ev["historical_pattern"],
        change_summary=ev["change_summary"],
        recommended_action_en=ev["recommended_action_en"],
        recommended_action_ta=ev["recommended_action_ta"],
        clinical_source=ev["clinical_source"],
        disclaimer=ev["disclaimer"],
    )
    db.add(assessment)

    if ev["concern_level"] in ("monitor", "contact_professional", "urgent"):
        alert = HealthAlert(
            user_id=user.id,
            stage=stage,
            severity=ev["concern_level"],
            title=ev["title_en"],
            message=f"{rec.symptom_name} (severity {rec.severity_score}/5) — {ev['change_summary']}",
            recommended_action=ev["recommended_action_en"],
            source_rule_id=ev["matched_rule_id"],
            related_record_id=rec.id,
        )
        db.add(alert)
        if ev["concern_level"] in ("contact_professional", "urgent"):
            create_notification(
                db,
                user_id=user.id,
                notification_type="alert",
                title=f"Health Alert: {ev['title_en']}",
                body=ev["recommended_action_en"],
                related_entity_type="symptom",
                related_entity_id=rec.id,
            )

    record_timeline_event(
        db,
        user_id=user.id,
        stage=stage,
        event_type="symptom_recorded",
        title=f"Symptom: {rec.symptom_name} ({rec.severity_score}/5)",
        description=f"Concern level: {ev['concern_level'].replace('_', ' ').title()}",
        source=payload.input_mode,
        related_record_id=rec.id,
    )
    db.commit()
    return {
        "symptom": {
            "id": rec.id,
            "symptom_name": rec.symptom_name,
            "severity_score": rec.severity_score,
            "stage": rec.stage,
            "duration_hours": rec.duration_hours,
            "frequency": rec.frequency,
            "notes": rec.notes,
            "recorded_at": rec.recorded_at.isoformat(),
        },
        "assessment": ev,
    }


@router.get("/symptoms")
def list_symptoms(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(SymptomRecord)
        .filter(SymptomRecord.user_id == user.id)
        .order_by(SymptomRecord.recorded_at.desc())
        .limit(50)
        .all()
    )
    assessments = (
        db.query(SymptomAssessment)
        .filter(SymptomAssessment.user_id == user.id, SymptomAssessment.symptom_record_id.in_([r.id for r in rows]))
        .all()
        if rows
        else []
    )
    amap = {a.symptom_record_id: a for a in assessments}
    return [
        {
            "id": r.id,
            "symptom_name": r.symptom_name,
            "severity_score": r.severity_score,
            "duration_hours": r.duration_hours,
            "frequency": r.frequency,
            "input_mode": r.input_mode,
            "notes": r.notes,
            "recorded_at": r.recorded_at.isoformat(),
            "assessment": (
                {
                    "concern_level": amap[r.id].concern_level,
                    "matched_rule_id": amap[r.id].matched_rule_id,
                    "rule_version": amap[r.id].rule_version,
                    "change_summary": amap[r.id].change_summary,
                    "recommended_action_en": amap[r.id].recommended_action_en,
                    "recommended_action_ta": amap[r.id].recommended_action_ta,
                    "clinical_source": amap[r.id].clinical_source,
                }
                if r.id in amap
                else None
            ),
        }
        for r in rows
    ]


@router.get("/symptoms/history")
def get_symptom_history(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    return list_symptoms(user, db)


@router.post("/symptoms/assess")
def assess_symptom_preview(payload: SymptomCreateRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    stage = get_current_stage(db, user.id)
    prev = db.query(SymptomRecord).filter(SymptomRecord.user_id == user.id).limit(20).all()
    return evaluate_symptom(
        stage=stage,
        symptom_name=payload.symptom_name,
        severity_score=payload.severity_score,
        duration_hours=payload.duration_hours,
        notes=payload.notes,
        previous_records=[{"symptom_name": p.symptom_name, "severity_score": p.severity_score} for p in prev],
    )


@router.post("/health/alerts/{alert_id}/dismiss")
def dismiss_alert(alert_id: str, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    alert = db.query(HealthAlert).filter(HealthAlert.id == alert_id, HealthAlert.user_id == user.id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.is_dismissed = True
    db.commit()
    return {"dismissed": True}


@router.post("/health/measurements")
def add_measurement(payload: MeasurementRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    stage = get_current_stage(db, user.id)
    m = HealthMeasurement(
        user_id=user.id,
        stage=stage,
        measurement_type=payload.measurement_type,
        value_primary=payload.value_primary,
        value_secondary=payload.value_secondary,
        unit=payload.unit,
        source=payload.source,
        metadata_json=payload.metadata or {},
    )
    db.add(m)
    db.flush()
    record_timeline_event(
        db,
        user_id=user.id,
        stage=stage,
        event_type=f"measurement_{payload.measurement_type}",
        title=f"{payload.measurement_type.replace('_', ' ').title()}: {payload.value_primary}{f'/{payload.value_secondary}' if payload.value_secondary else ''} {payload.unit or ''}".strip(),
        related_record_id=m.id,
    )
    db.commit()
    return {"id": m.id, "recorded_at": m.recorded_at.isoformat()}


@router.get("/health/measurements")
def list_measurements(
    measurement_type: Optional[str] = None,
    user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(HealthMeasurement).filter(HealthMeasurement.user_id == user.id)
    if measurement_type:
        q = q.filter(HealthMeasurement.measurement_type == measurement_type)
    rows = q.order_by(HealthMeasurement.recorded_at.asc()).limit(60).all()
    return [
        {
            "id": r.id,
            "measurement_type": r.measurement_type,
            "value_primary": r.value_primary,
            "value_secondary": r.value_secondary,
            "unit": r.unit,
            "source": r.source,
            "metadata": r.metadata_json,
            "recorded_at": r.recorded_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/health/menstrual")
def add_menstrual_cycle(payload: MenstrualCycleRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    last = (
        db.query(MenstrualCycle)
        .filter(MenstrualCycle.user_id == user.id, MenstrualCycle.period_start_date < payload.period_start_date)
        .order_by(MenstrualCycle.period_start_date.desc())
        .first()
    )
    calc_len = payload.cycle_length_days
    if not calc_len and last:
        diff = (payload.period_start_date - last.period_start_date).days
        if 15 <= diff <= 90:
            calc_len = diff

    c = MenstrualCycle(
        user_id=user.id,
        period_start_date=payload.period_start_date,
        period_end_date=payload.period_end_date,
        cycle_length_days=calc_len or 28,
        flow_intensity=payload.flow_intensity,
        cycle_regularity=payload.cycle_regularity,
        symptoms=payload.symptoms or [],
        notes=payload.notes,
    )
    db.add(c)
    db.flush()
    record_timeline_event(
        db,
        user_id=user.id,
        stage="pre_pregnancy",
        event_type="menstrual_period",
        title=f"Period started ({payload.period_start_date.isoformat()})",
        description=f"Flow: {payload.flow_intensity}, Est. cycle length: {c.cycle_length_days} days",
        related_record_id=c.id,
    )
    db.commit()
    return {"id": c.id, "cycle_length_days": c.cycle_length_days}


@router.get("/health/menstrual")
def list_menstrual_cycles(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(MenstrualCycle)
        .filter(MenstrualCycle.user_id == user.id)
        .order_by(MenstrualCycle.period_start_date.desc())
        .all()
    )
    lengths = [r.cycle_length_days or 28 for r in rows]
    avg = round(sum(lengths) / len(lengths), 1) if lengths else 28.0
    variability = round(max(lengths) - min(lengths), 1) if len(lengths) >= 2 else 0.0
    next_est = (rows[0].period_start_date + timedelta(days=int(round(avg)))) if rows else None
    return {
        "cycles": [
            {
                "id": r.id,
                "period_start_date": r.period_start_date.isoformat(),
                "period_end_date": r.period_end_date.isoformat() if r.period_end_date else None,
                "cycle_length_days": r.cycle_length_days,
                "flow_intensity": r.flow_intensity,
                "cycle_regularity": r.cycle_regularity,
                "symptoms": r.symptoms or [],
                "notes": r.notes,
            }
            for r in rows
        ],
        "average_cycle_length": avg,
        "variability_days": variability,
        "estimated_next_period": next_est.isoformat() if next_est else None,
        "disclaimer": "Next period date is an estimate based on your recorded history, not a clinical fertility guarantee.",
    }


@router.post("/health/goals")
def create_goal(payload: GoalCreateRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    stage = get_current_stage(db, user.id)
    g = HealthGoal(
        user_id=user.id,
        stage=stage,
        title=payload.title,
        category=payload.category,
        target_value=payload.target_value,
        current_value=payload.current_value,
        unit=payload.unit,
    )
    db.add(g)
    db.commit()
    return {"id": g.id, "title": g.title}


@router.get("/health/goals")
def list_goals(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(HealthGoal).filter(HealthGoal.user_id == user.id).order_by(HealthGoal.created_at.desc()).all()
    return [
        {
            "id": g.id,
            "title": g.title,
            "category": g.category,
            "current_value": g.current_value,
            "target_value": g.target_value,
            "unit": g.unit,
            "status": g.status,
        }
        for g in rows
    ]


@router.put("/health/goals/{goal_id}")
def update_goal(goal_id: str, payload: dict, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    g = db.query(HealthGoal).filter(HealthGoal.id == goal_id, HealthGoal.user_id == user.id).first()
    if not g:
        raise HTTPException(status_code=404, detail="Goal not found")
    if "current_value" in payload:
        g.current_value = float(payload["current_value"])
    if "status" in payload:
        g.status = str(payload["status"])
    db.commit()
    return {"id": g.id, "current_value": g.current_value, "status": g.status}
