"""Normalized SQLAlchemy 2.0 models matching the Supabase PostgreSQL schema."""
from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Any, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    TypeDecorator,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class GUID(TypeDecorator):
    """Platform-independent UUID type: native PostgreSQL UUID, SQLite String(36)."""

    impl = String(36)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID(as_uuid=False))
        return dialect.type_descriptor(String(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return str(uuid.UUID(str(value)))

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return str(value)


def new_uuid() -> str:
    return str(uuid.uuid4())


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UserProfile(Base):
    __tablename__ = "profiles"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    email: Mapped[Optional[str]] = mapped_column(String(255), unique=True, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(30), index=True)
    auth_provider: Mapped[str] = mapped_column(String(30), default="supabase")
    full_name: Mapped[str] = mapped_column(String(160), default="")
    date_of_birth: Mapped[Optional[date]] = mapped_column(Date)
    city: Mapped[Optional[str]] = mapped_column(String(120))
    state: Mapped[str] = mapped_column(String(120), default="Tamil Nadu")
    preferred_language: Mapped[str] = mapped_column(String(10), default="en")
    role: Mapped[str] = mapped_column(String(30), default="mother")
    blood_group: Mapped[Optional[str]] = mapped_column(String(12))
    height_cm: Mapped[Optional[float]] = mapped_column(Float)
    weight_kg: Mapped[Optional[float]] = mapped_column(Float)
    previous_conditions: Mapped[list[str]] = mapped_column(JSON, default=list)
    current_medicines: Mapped[list[str]] = mapped_column(JSON, default=list)
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    onboarding_step: Mapped[int] = mapped_column(Integer, default=1)
    consent_accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    consent_version: Mapped[str] = mapped_column(String(20), default="1.0")
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), unique=True, index=True)
    language: Mapped[str] = mapped_column(String(10), default="en")
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata")
    dietary_preference: Mapped[str] = mapped_column(String(30), default="vegetarian")
    food_allergies: Mapped[list[str]] = mapped_column(JSON, default=list)
    disliked_foods: Mapped[list[str]] = mapped_column(JSON, default=list)
    preferred_foods: Mapped[list[str]] = mapped_column(JSON, default=list)
    local_foods: Mapped[list[str]] = mapped_column(JSON, default=list)
    medical_dietary_restrictions: Mapped[Optional[str]] = mapped_column(Text)
    doctor_prescribed_diet: Mapped[Optional[str]] = mapped_column(Text)
    voice_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class UserSetting(Base):
    __tablename__ = "user_settings"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), unique=True, index=True)
    show_sensitive_on_lockscreen: Mapped[bool] = mapped_column(Boolean, default=False)
    ai_save_conversations: Mapped[bool] = mapped_column(Boolean, default=True)
    analytics_opt_in: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class EmergencyContact(Base):
    __tablename__ = "emergency_contacts"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    relationship: Mapped[Optional[str]] = mapped_column(String(60))
    phone: Mapped[str] = mapped_column(String(30))
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MaternalStage(Base):
    __tablename__ = "maternal_stages"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    stage: Mapped[str] = mapped_column(String(30))  # pre_pregnancy | pregnancy | postpartum
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    transition_notes: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PregnancyProfile(Base):
    __tablename__ = "pregnancy_profiles"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    stage_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("maternal_stages.id", ondelete="SET NULL"))
    lmp_date: Mapped[Optional[date]] = mapped_column(Date)
    expected_delivery_date: Mapped[Optional[date]] = mapped_column(Date)
    current_week: Mapped[Optional[int]] = mapped_column(Integer)
    fetus_count: Mapped[str] = mapped_column(String(20), default="one")
    high_risk_flags: Mapped[list[str]] = mapped_column(JSON, default=list)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class PostpartumProfile(Base):
    __tablename__ = "postpartum_profiles"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    stage_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("maternal_stages.id", ondelete="SET NULL"))
    delivery_date: Mapped[Optional[date]] = mapped_column(Date)
    delivery_type: Mapped[Optional[str]] = mapped_column(String(30))
    baby_count: Mapped[int] = mapped_column(Integer, default=1)
    is_breastfeeding: Mapped[bool] = mapped_column(Boolean, default=True)
    complications: Mapped[Optional[str]] = mapped_column(Text)
    recovery_concerns: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class MenstrualCycle(Base):
    __tablename__ = "menstrual_cycles"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    period_start_date: Mapped[date] = mapped_column(Date, index=True)
    period_end_date: Mapped[Optional[date]] = mapped_column(Date)
    cycle_length_days: Mapped[Optional[int]] = mapped_column(Integer)
    flow_intensity: Mapped[Optional[str]] = mapped_column(String(20))
    cycle_regularity: Mapped[Optional[str]] = mapped_column(String(30))
    symptoms: Mapped[list[str]] = mapped_column(JSON, default=list)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class HealthMeasurement(Base):
    __tablename__ = "health_measurements"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    stage: Mapped[str] = mapped_column(String(30))
    measurement_type: Mapped[str] = mapped_column(String(40), index=True)
    value_primary: Mapped[Optional[float]] = mapped_column(Float)
    value_secondary: Mapped[Optional[float]] = mapped_column(Float)
    unit: Mapped[Optional[str]] = mapped_column(String(30))
    source: Mapped[str] = mapped_column(String(30), default="user_entered")
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column("metadata", JSON, default=dict)


class HealthGoal(Base):
    __tablename__ = "health_goals"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    stage: Mapped[str] = mapped_column(String(30))
    title: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(40))
    target_value: Mapped[Optional[float]] = mapped_column(Float)
    current_value: Mapped[float] = mapped_column(Float, default=0)
    unit: Mapped[Optional[str]] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


# --- Nutrition ---
class FoodCatalog(Base):
    __tablename__ = "food_catalog"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    code: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    name_en: Mapped[str] = mapped_column(String(160))
    name_ta: Mapped[str] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(60))
    dietary_type: Mapped[str] = mapped_column(String(30))
    serving_size_label: Mapped[str] = mapped_column(String(100))
    serving_grams: Mapped[float] = mapped_column(Float)
    region_tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    season_tags: Mapped[list[str]] = mapped_column(JSON, default=lambda: ["all"])
    stage_suitability: Mapped[list[str]] = mapped_column(JSON, default=lambda: ["pre_pregnancy", "pregnancy", "postpartum"])
    allergen_tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    caution_note_en: Mapped[Optional[str]] = mapped_column(Text)
    caution_note_ta: Mapped[Optional[str]] = mapped_column(Text)
    source_reference: Mapped[str] = mapped_column(String(255), default="IFCT-2017 / NIN Estimate (Clinician review configurable)")


class FoodNutrient(Base):
    __tablename__ = "food_nutrients"
    __table_args__ = (UniqueConstraint("food_id", "nutrient_key", name="uq_food_nutrient"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    food_id: Mapped[str] = mapped_column(GUID(), ForeignKey("food_catalog.id", ondelete="CASCADE"), index=True)
    nutrient_key: Mapped[str] = mapped_column(String(30))
    amount_per_serving: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(20))


class NutritionGoal(Base):
    __tablename__ = "nutrition_goals"
    __table_args__ = (UniqueConstraint("user_id", "stage", "nutrient_key", name="uq_user_stage_nutrient"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    stage: Mapped[str] = mapped_column(String(30))
    nutrient_key: Mapped[str] = mapped_column(String(30))
    target_amount: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(20))
    source_reference: Mapped[str] = mapped_column(String(255), default="ICMR-NIN 2020 Reference (Clinician review configurable)")
    is_custom: Mapped[bool] = mapped_column(Boolean, default=False)


class MealPlan(Base):
    __tablename__ = "meal_plans"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    stage: Mapped[str] = mapped_column(String(30))
    week_start_date: Mapped[date] = mapped_column(Date, index=True)
    region: Mapped[str] = mapped_column(String(120), default="Tamil Nadu")
    season: Mapped[str] = mapped_column(String(40), default="all")
    status: Mapped[str] = mapped_column(String(20), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MealPlanItem(Base):
    __tablename__ = "meal_plan_items"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    meal_plan_id: Mapped[str] = mapped_column(GUID(), ForeignKey("meal_plans.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    food_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("food_catalog.id", ondelete="SET NULL"))
    food_name_en: Mapped[str] = mapped_column(String(160))
    food_name_ta: Mapped[str] = mapped_column(String(160))
    day_of_week: Mapped[int] = mapped_column(Integer)
    planned_date: Mapped[date] = mapped_column(Date, index=True)
    meal_type: Mapped[str] = mapped_column(String(30))
    suggested_time: Mapped[str] = mapped_column(String(20))
    portion_label: Mapped[str] = mapped_column(String(100))
    primary_nutrient: Mapped[Optional[str]] = mapped_column(String(30))
    nutrients_json: Mapped[dict[str, float]] = mapped_column(JSON, default=dict)


class FoodLog(Base):
    __tablename__ = "food_logs"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    meal_plan_item_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("meal_plan_items.id", ondelete="SET NULL"), index=True)
    food_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("food_catalog.id", ondelete="SET NULL"))
    log_date: Mapped[date] = mapped_column(Date, index=True)
    status: Mapped[str] = mapped_column(String(20), default="planned")  # planned | completed | missed | snoozed | replaced
    food_name: Mapped[str] = mapped_column(String(160))
    portion_label: Mapped[Optional[str]] = mapped_column(String(100))
    nutrients_consumed: Mapped[dict[str, float]] = mapped_column(JSON, default=dict)
    logged_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    source: Mapped[str] = mapped_column(String(30), default="app")
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(120), unique=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class FoodReplacement(Base):
    __tablename__ = "food_replacements"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    missed_food_log_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("food_logs.id", ondelete="SET NULL"))
    original_food_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("food_catalog.id", ondelete="SET NULL"))
    selected_food_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("food_catalog.id", ondelete="SET NULL"))
    target_nutrient: Mapped[str] = mapped_column(String(30))
    choices_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    selected_choice_index: Mapped[Optional[int]] = mapped_column(Integer)
    applied_to_next_week: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# --- Symptoms & Warnings ---
class SymptomRecord(Base):
    __tablename__ = "symptom_records"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    stage: Mapped[str] = mapped_column(String(30))
    symptom_name: Mapped[str] = mapped_column(String(120))
    severity_score: Mapped[int] = mapped_column(Integer)
    duration_hours: Mapped[Optional[float]] = mapped_column(Float)
    frequency: Mapped[Optional[str]] = mapped_column(String(60))
    input_mode: Mapped[str] = mapped_column(String(20), default="form")
    notes: Mapped[Optional[str]] = mapped_column(Text)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class SymptomAssessment(Base):
    __tablename__ = "symptom_assessments"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    symptom_record_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("symptom_records.id", ondelete="CASCADE"))
    matched_rule_id: Mapped[Optional[str]] = mapped_column(String(60))
    rule_version: Mapped[Optional[str]] = mapped_column(String(20))
    concern_level: Mapped[str] = mapped_column(String(30))
    historical_pattern: Mapped[Optional[str]] = mapped_column(Text)
    change_summary: Mapped[Optional[str]] = mapped_column(Text)
    recommended_action_en: Mapped[str] = mapped_column(Text)
    recommended_action_ta: Mapped[str] = mapped_column(Text)
    clinical_source: Mapped[str] = mapped_column(String(255), default="MomNMe! Rule Catalog (Clinician review required)")
    disclaimer: Mapped[str] = mapped_column(Text, default="Rule-based guidance only; not a medical diagnosis.")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class HealthAlert(Base):
    __tablename__ = "health_alerts"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    stage: Mapped[str] = mapped_column(String(30))
    severity: Mapped[str] = mapped_column(String(30))
    title: Mapped[str] = mapped_column(String(200))
    message: Mapped[str] = mapped_column(Text)
    recommended_action: Mapped[str] = mapped_column(Text)
    source_rule_id: Mapped[Optional[str]] = mapped_column(String(60))
    is_dismissed: Mapped[bool] = mapped_column(Boolean, default=False)
    related_record_id: Mapped[Optional[str]] = mapped_column(GUID())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


# --- Medical Records, Appointments & Follow-ups ---
class MedicalDocument(Base):
    __tablename__ = "medical_documents"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    document_type: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(200))
    storage_backend: Mapped[str] = mapped_column(String(20), default="local_private")
    storage_path: Mapped[str] = mapped_column(String(500))
    mime_type: Mapped[str] = mapped_column(String(120))
    file_size_bytes: Mapped[int] = mapped_column(Integer)
    uploaded_for: Mapped[str] = mapped_column(String(15), default="mother")
    baby_id: Mapped[Optional[str]] = mapped_column(GUID())
    document_date: Mapped[Optional[date]] = mapped_column(Date)
    extraction_status: Mapped[str] = mapped_column(String(20), default="pending")
    verification_status: Mapped[str] = mapped_column(String(30), default="user_uploaded")
    metadata_json: Mapped[dict[str, Any]] = mapped_column("metadata", JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class DocumentExtraction(Base):
    __tablename__ = "document_extractions"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    document_id: Mapped[str] = mapped_column(GUID(), ForeignKey("medical_documents.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    extracted_text: Mapped[Optional[str]] = mapped_column(Text)
    summary: Mapped[Optional[str]] = mapped_column(Text)
    key_fields: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    confidence_note: Mapped[Optional[str]] = mapped_column(Text)
    engine: Mapped[str] = mapped_column(String(60), default="pymupdf")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Consultation(Base):
    __tablename__ = "consultations"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    doctor_name: Mapped[str] = mapped_column(String(160))
    hospital: Mapped[Optional[str]] = mapped_column(String(200))
    consultation_date: Mapped[date] = mapped_column(Date)
    consultation_time: Mapped[Optional[str]] = mapped_column(String(20))
    purpose: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    document_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("medical_documents.id", ondelete="SET NULL"))
    follow_up_date: Mapped[Optional[date]] = mapped_column(Date)
    voice_note_transcript: Mapped[Optional[str]] = mapped_column(Text)
    voice_note_label: Mapped[str] = mapped_column(String(160), default="Patient-created recollection (not verified doctor instruction)")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    patient_type: Mapped[str] = mapped_column(String(15), default="mother")
    baby_id: Mapped[Optional[str]] = mapped_column(GUID())
    title: Mapped[str] = mapped_column(String(200))
    appointment_type: Mapped[str] = mapped_column(String(40), default="checkup")
    recommended_date: Mapped[Optional[date]] = mapped_column(Date)
    scheduled_date: Mapped[date] = mapped_column(Date, index=True)
    scheduled_time: Mapped[Optional[str]] = mapped_column(String(20))
    doctor_name: Mapped[Optional[str]] = mapped_column(String(160))
    hospital: Mapped[Optional[str]] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), default="upcoming")  # upcoming | completed | missed | rescheduled
    attached_document_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("medical_documents.id", ondelete="SET NULL"))
    notes: Mapped[Optional[str]] = mapped_column(Text)
    next_followup_date: Mapped[Optional[date]] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class FollowupTask(Base):
    __tablename__ = "followup_tasks"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    appointment_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("appointments.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[Optional[str]] = mapped_column(Text)
    due_date: Mapped[Optional[date]] = mapped_column(Date)
    priority: Mapped[str] = mapped_column(String(20), default="medium")
    status: Mapped[str] = mapped_column(String(20), default="open")  # open | completed | dismissed
    source_event: Mapped[Optional[str]] = mapped_column(String(60))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MedicineAdherenceLog(Base):
    __tablename__ = "medicine_logs"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    medicine_name: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(20))  # taken | not_taken | later
    logged_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    notes: Mapped[Optional[str]] = mapped_column(Text)


# --- Postpartum & Baby ---
class MotherRecovery(Base):
    __tablename__ = "mother_recovery"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    bleeding_level: Mapped[Optional[str]] = mapped_column(String(20))
    pain_level: Mapped[Optional[int]] = mapped_column(Integer)
    wound_status: Mapped[Optional[str]] = mapped_column(String(120))
    fatigue_level: Mapped[Optional[int]] = mapped_column(Integer)
    fever_reported: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[Optional[str]] = mapped_column(Text)


class MotherMood(Base):
    __tablename__ = "mother_mood"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    mood_label: Mapped[str] = mapped_column(String(30))
    mood_score: Mapped[int] = mapped_column(Integer)
    stress_level: Mapped[Optional[int]] = mapped_column(Integer)
    energy_level: Mapped[Optional[int]] = mapped_column(Integer)
    needs_support: Mapped[bool] = mapped_column(Boolean, default=False)
    epds_score: Mapped[Optional[int]] = mapped_column(Integer)
    distress_flag: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[Optional[str]] = mapped_column(Text)


class MotherSleep(Base):
    __tablename__ = "mother_sleep"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    bedtime: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    wake_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    duration_hours: Mapped[float] = mapped_column(Float)
    interruptions: Mapped[int] = mapped_column(Integer, default=0)
    wake_reason: Mapped[Optional[str]] = mapped_column(String(160))
    quality_score: Mapped[Optional[int]] = mapped_column(Integer)
    fatigue_level: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class BreastfeedingLog(Base):
    __tablename__ = "breastfeeding_logs"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    baby_id: Mapped[Optional[str]] = mapped_column(GUID())
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    duration_minutes: Mapped[int] = mapped_column(Integer)
    side: Mapped[str] = mapped_column(String(20), default="both")
    difficulty_notes: Mapped[Optional[str]] = mapped_column(Text)
    discomfort_reported: Mapped[bool] = mapped_column(Boolean, default=False)


class BabyProfile(Base):
    __tablename__ = "baby_profiles"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    date_of_birth: Mapped[date] = mapped_column(Date)
    sex: Mapped[Optional[str]] = mapped_column(String(20))
    birth_weight_kg: Mapped[Optional[float]] = mapped_column(Float)
    birth_length_cm: Mapped[Optional[float]] = mapped_column(Float)
    head_circumference_cm: Mapped[Optional[float]] = mapped_column(Float)
    gestational_age_weeks: Mapped[Optional[float]] = mapped_column(Float)
    birth_notes: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class BabyGrowth(Base):
    __tablename__ = "baby_growth"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    baby_id: Mapped[str] = mapped_column(GUID(), ForeignKey("baby_profiles.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    measured_date: Mapped[date] = mapped_column(Date)
    weight_kg: Mapped[Optional[float]] = mapped_column(Float)
    length_cm: Mapped[Optional[float]] = mapped_column(Float)
    head_circumference_cm: Mapped[Optional[float]] = mapped_column(Float)
    notes: Mapped[Optional[str]] = mapped_column(Text)


class BabyFeeding(Base):
    __tablename__ = "baby_feeding"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    baby_id: Mapped[str] = mapped_column(GUID(), ForeignKey("baby_profiles.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    feeding_type: Mapped[str] = mapped_column(String(25))
    fed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    duration_minutes: Mapped[Optional[int]] = mapped_column(Integer)
    quantity_ml: Mapped[Optional[float]] = mapped_column(Float)
    notes: Mapped[Optional[str]] = mapped_column(Text)


class BabySleep(Base):
    __tablename__ = "baby_sleep"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    baby_id: Mapped[str] = mapped_column(GUID(), ForeignKey("baby_profiles.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    sleep_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    wake_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    duration_minutes: Mapped[Optional[int]] = mapped_column(Integer)
    notes: Mapped[Optional[str]] = mapped_column(Text)


class BabyDiaper(Base):
    __tablename__ = "baby_diaper_logs"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    baby_id: Mapped[str] = mapped_column(GUID(), ForeignKey("baby_profiles.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    diaper_type: Mapped[str] = mapped_column(String(15))
    logged_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    stool_observation: Mapped[Optional[str]] = mapped_column(String(160))
    notes: Mapped[Optional[str]] = mapped_column(Text)


class BabyVaccination(Base):
    __tablename__ = "baby_vaccinations"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    baby_id: Mapped[str] = mapped_column(GUID(), ForeignKey("baby_profiles.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    vaccine_name: Mapped[str] = mapped_column(String(160))
    recommended_age_label: Mapped[str] = mapped_column(String(60))
    recommended_date: Mapped[Optional[date]] = mapped_column(Date)
    completed_date: Mapped[Optional[date]] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    document_id: Mapped[Optional[str]] = mapped_column(GUID())
    notes: Mapped[Optional[str]] = mapped_column(Text)


class BabyMilestone(Base):
    __tablename__ = "baby_milestones"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    baby_id: Mapped[str] = mapped_column(GUID(), ForeignKey("baby_profiles.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    category: Mapped[str] = mapped_column(String(30))  # motor | communication | social
    milestone_name: Mapped[str] = mapped_column(String(200))
    expected_age_range: Mapped[str] = mapped_column(String(60))
    observed_date: Mapped[Optional[date]] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="not_yet")
    parent_notes: Mapped[Optional[str]] = mapped_column(Text)


# --- Central Timeline ---
class HealthTimelineEvent(Base):
    __tablename__ = "health_timeline_events"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    subject_type: Mapped[str] = mapped_column(String(15), default="mother")
    baby_id: Mapped[Optional[str]] = mapped_column(GUID())
    stage: Mapped[str] = mapped_column(String(30))
    event_type: Mapped[str] = mapped_column(String(50), index=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[Optional[str]] = mapped_column(Text)
    event_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    source: Mapped[str] = mapped_column(String(40), default="app")
    related_record_id: Mapped[Optional[str]] = mapped_column(GUID())
    metadata_json: Mapped[dict[str, Any]] = mapped_column("metadata", JSON, default=dict)


# --- Partner Referral & Permissions ---
class PartnerInvitation(Base):
    __tablename__ = "partner_invitations"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    mother_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    referral_code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    token_hash: Mapped[str] = mapped_column(String(128))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    max_uses: Mapped[int] = mapped_column(Integer, default=1)
    uses_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PartnerRelationship(Base):
    __tablename__ = "partner_relationships"
    __table_args__ = (UniqueConstraint("mother_id", "partner_id", name="uq_mother_partner"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    mother_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    partner_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    invitation_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("partner_invitations.id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending | approved | rejected | disconnected
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class PartnerPermission(Base):
    __tablename__ = "partner_permissions"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    relationship_id: Mapped[str] = mapped_column(GUID(), ForeignKey("partner_relationships.id", ondelete="CASCADE"), unique=True)
    share_pregnancy_progress: Mapped[bool] = mapped_column(Boolean, default=True)
    share_appointments: Mapped[bool] = mapped_column(Boolean, default=True)
    share_food_schedule: Mapped[bool] = mapped_column(Boolean, default=False)
    share_nutrition_progress: Mapped[bool] = mapped_column(Boolean, default=False)
    share_reminders: Mapped[bool] = mapped_column(Boolean, default=False)
    share_baby_development: Mapped[bool] = mapped_column(Boolean, default=False)
    # Explicitly private unless explicitly toggled in future clinician-verified flows
    share_medical_documents: Mapped[bool] = mapped_column(Boolean, default=False)
    share_mental_health: Mapped[bool] = mapped_column(Boolean, default=False)
    share_personal_notes: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class PartnerAccessLog(Base):
    __tablename__ = "partner_access_logs"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    relationship_id: Mapped[str] = mapped_column(GUID(), ForeignKey("partner_relationships.id", ondelete="CASCADE"), index=True)
    actor_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"))
    action: Mapped[str] = mapped_column(String(80))
    resource: Mapped[Optional[str]] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# --- Notifications & AI ---
class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    notification_type: Mapped[str] = mapped_column(String(30))
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    safe_lockscreen_body: Mapped[str] = mapped_column(String(200), default="You have a MomNMe! update. Open the app to view.")
    action_options: Mapped[list[dict[str, str]]] = mapped_column(JSON, default=list)
    related_entity_type: Mapped[Optional[str]] = mapped_column(String(40))
    related_entity_id: Mapped[Optional[str]] = mapped_column(GUID())
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(20), default="active")
    scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    snoozed_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class NotificationAction(Base):
    __tablename__ = "notification_actions"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    notification_id: Mapped[str] = mapped_column(GUID(), ForeignKey("notifications.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    action_taken: Mapped[str] = mapped_column(String(40))
    idempotency_key: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    result_summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    acted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class NotificationPreference(Base):
    __tablename__ = "notification_preferences"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), unique=True, index=True)
    push_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    food_reminders: Mapped[bool] = mapped_column(Boolean, default=True)
    medicine_reminders: Mapped[bool] = mapped_column(Boolean, default=True)
    appointment_reminders: Mapped[bool] = mapped_column(Boolean, default=True)
    symptom_checkins: Mapped[bool] = mapped_column(Boolean, default=True)
    baby_reminders: Mapped[bool] = mapped_column(Boolean, default=True)
    quiet_hours_start: Mapped[str] = mapped_column(String(10), default="22:00")
    quiet_hours_end: Mapped[str] = mapped_column(String(10), default="07:00")
    fcm_token: Mapped[Optional[str]] = mapped_column(String(255))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class AIConversation(Base):
    __tablename__ = "ai_conversations"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    stage: Mapped[str] = mapped_column(String(30))
    title: Mapped[str] = mapped_column(String(200), default="MomNMe! Health Chat")
    language: Mapped[str] = mapped_column(String(10), default="en")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class AIMessage(Base):
    __tablename__ = "ai_messages"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    conversation_id: Mapped[str] = mapped_column(GUID(), ForeignKey("ai_conversations.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text)
    tool_calls: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    safety_flags: Mapped[list[str]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AIToolAuditLog(Base):
    __tablename__ = "ai_tool_logs"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    conversation_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("ai_conversations.id", ondelete="SET NULL"))
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    tool_name: Mapped[str] = mapped_column(String(80))
    input_args: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DomainEventOutbox(Base):
    __tablename__ = "domain_event_outbox"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    event_type: Mapped[str] = mapped_column(String(60))
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LocalCredential(Base):
    """Used ONLY in SQLite local dev fallback when Supabase Auth is not configured."""

    __tablename__ = "local_auth_credentials"

    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
