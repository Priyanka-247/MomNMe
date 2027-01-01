"""Smart Indian Nutrition API routes including 3-Choice Food Replacement."""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import (
    FoodCatalog,
    FoodLog,
    FoodNutrient,
    FoodReplacement,
    MealPlan,
    MealPlanItem,
    UserPreference,
    UserProfile,
)
from app.nutrition.engine import (
    answer_food_question,
    compute_weekly_analysis,
    ensure_nutrition_goals,
    generate_three_choices,
    generate_weekly_plan,
    seed_food_catalog,
)
from app.nutrition.food_data import NUTRIENT_META
from app.services.timeline_service import get_current_stage, record_timeline_event

router = APIRouter(prefix="/nutrition", tags=["Nutrition"])


class GeneratePlanRequest(BaseModel):
    region: Optional[str] = None
    week_start_date: Optional[date] = None
    force_regenerate: bool = True


class FoodLogCreateRequest(BaseModel):
    food_id: Optional[str] = None
    food_name: str
    meal_plan_item_id: Optional[str] = None
    log_date: Optional[date] = None
    status: str = Field(default="completed", pattern="^(planned|completed|missed|snoozed|replaced)$")
    portion_label: Optional[str] = "1 serving"
    idempotency_key: Optional[str] = None


class FoodLogUpdateRequest(BaseModel):
    status: str = Field(pattern="^(planned|completed|missed|snoozed|replaced)$")


class ReplacementRequest(BaseModel):
    missed_food_log_id: Optional[str] = None
    original_food_id: Optional[str] = None
    target_nutrient: Optional[str] = None
    exclude_ids: Optional[list[str]] = None


class SelectReplacementRequest(BaseModel):
    replacement_id: str
    selected_choice_index: int = Field(ge=1, le=3)


class FoodAskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=600)
    language: Optional[str] = None


@router.get("/catalog")
def get_food_catalog(db: Session = Depends(get_db)):
    seed_food_catalog(db)
    foods = db.query(FoodCatalog).all()
    nutrients = db.query(FoodNutrient).all()
    nmap: dict[str, dict[str, float]] = {}
    for n in nutrients:
        nmap.setdefault(n.food_id, {})[n.nutrient_key] = n.amount_per_serving
    return [
        {
            "id": f.id,
            "code": f.code,
            "name_en": f.name_en,
            "name_ta": f.name_ta,
            "category": f.category,
            "dietary_type": f.dietary_type,
            "serving_size_label": f.serving_size_label,
            "region_tags": f.region_tags,
            "season_tags": f.season_tags,
            "allergen_tags": f.allergen_tags,
            "caution_note_en": f.caution_note_en,
            "caution_note_ta": f.caution_note_ta,
            "nutrients": nmap.get(f.id, {}),
        }
        for f in foods
    ]


@router.get("/goals")
def get_goals(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    stage = get_current_stage(db, user.id)
    goals = ensure_nutrition_goals(db, user.id, stage)
    return {
        "stage": stage,
        "goals": [
            {
                "id": g.id,
                "nutrient_key": g.nutrient_key,
                "label_en": NUTRIENT_META.get(g.nutrient_key, {}).get("label_en", g.nutrient_key),
                "label_ta": NUTRIENT_META.get(g.nutrient_key, {}).get("label_ta", g.nutrient_key),
                "target_amount": g.target_amount,
                "unit": g.unit,
                "source_reference": g.source_reference,
            }
            for g in goals
        ],
    }


@router.get("/plan")
def get_plan(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    stage = get_current_stage(db, user.id)
    plan = generate_weekly_plan(db, user_id=user.id, stage=stage, region=user.state or user.city or "Tamil Nadu")
    items = (
        db.query(MealPlanItem)
        .filter(MealPlanItem.meal_plan_id == plan.id)
        .order_by(MealPlanItem.planned_date.asc(), MealPlanItem.suggested_time.asc())
        .all()
    )
    logs = db.query(FoodLog).filter(FoodLog.user_id == user.id, FoodLog.meal_plan_item_id.in_([i.id for i in items])).all() if items else []
    log_by_item = {l.meal_plan_item_id: l for l in logs}
    return {
        "id": plan.id,
        "stage": plan.stage,
        "week_start_date": plan.week_start_date.isoformat(),
        "region": plan.region,
        "season": plan.season,
        "items": [
            {
                "id": i.id,
                "food_id": i.food_id,
                "food_name_en": i.food_name_en,
                "food_name_ta": i.food_name_ta,
                "day_of_week": i.day_of_week,
                "planned_date": i.planned_date.isoformat(),
                "meal_type": i.meal_type,
                "suggested_time": i.suggested_time,
                "portion_label": i.portion_label,
                "primary_nutrient": i.primary_nutrient,
                "nutrients": i.nutrients_json,
                "log_id": log_by_item[i.id].id if i.id in log_by_item else None,
                "status": log_by_item[i.id].status if i.id in log_by_item else "planned",
            }
            for i in items
        ],
    }


@router.post("/plan")
def create_plan(payload: GeneratePlanRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    stage = get_current_stage(db, user.id)
    generate_weekly_plan(
        db,
        user_id=user.id,
        stage=stage,
        region=payload.region or user.state or user.city or "Tamil Nadu",
        week_start=payload.week_start_date,
        force_regenerate=payload.force_regenerate,
    )
    return get_plan(user, db)


@router.get("/daily")
def get_daily_foods(
    target_date: Optional[date] = Query(default=None),
    user: UserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    d = target_date or date.today()
    stage = get_current_stage(db, user.id)
    generate_weekly_plan(db, user_id=user.id, stage=stage, region=user.state or user.city or "Tamil Nadu")
    items = (
        db.query(MealPlanItem)
        .filter(MealPlanItem.user_id == user.id, MealPlanItem.planned_date == d)
        .order_by(MealPlanItem.suggested_time.asc())
        .all()
    )
    logs = db.query(FoodLog).filter(FoodLog.user_id == user.id, FoodLog.log_date == d).all()
    log_by_item = {l.meal_plan_item_id: l for l in logs if l.meal_plan_item_id}
    return {
        "date": d.isoformat(),
        "items": [
            {
                "id": i.id,
                "log_id": log_by_item[i.id].id if i.id in log_by_item else None,
                "food_id": i.food_id,
                "food_name_en": i.food_name_en,
                "food_name_ta": i.food_name_ta,
                "meal_type": i.meal_type,
                "suggested_time": i.suggested_time,
                "portion_label": i.portion_label,
                "primary_nutrient": i.primary_nutrient,
                "nutrients": i.nutrients_json,
                "status": log_by_item[i.id].status if i.id in log_by_item else "planned",
            }
            for i in items
        ],
    }


@router.post("/log")
def create_food_log(payload: FoodLogCreateRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.idempotency_key:
        existing = db.query(FoodLog).filter(FoodLog.idempotency_key == payload.idempotency_key).first()
        if existing:
            return {"id": existing.id, "status": existing.status, "duplicate_prevented": True}

    nutrients: dict[str, float] = {}
    if payload.food_id:
        for nr in db.query(FoodNutrient).filter(FoodNutrient.food_id == payload.food_id).all():
            nutrients[nr.nutrient_key] = nr.amount_per_serving

    flog = FoodLog(
        user_id=user.id,
        meal_plan_item_id=payload.meal_plan_item_id,
        food_id=payload.food_id,
        log_date=payload.log_date or date.today(),
        status=payload.status,
        food_name=payload.food_name,
        portion_label=payload.portion_label,
        nutrients_consumed=nutrients if payload.status == "completed" else {},
        idempotency_key=payload.idempotency_key,
    )
    db.add(flog)
    db.flush()
    record_timeline_event(
        db,
        user_id=user.id,
        event_type=f"food_{payload.status}",
        title=f"Food {payload.status}: {payload.food_name}",
        related_record_id=flog.id,
    )
    db.commit()
    return {"id": flog.id, "status": flog.status, "nutrients": flog.nutrients_consumed}


@router.put("/log/{log_id}")
def update_food_log(log_id: str, payload: FoodLogUpdateRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    flog = db.query(FoodLog).filter(FoodLog.id == log_id, FoodLog.user_id == user.id).first()
    if not flog:
        raise HTTPException(status_code=404, detail="Food log not found")

    flog.status = payload.status
    flog.logged_at = datetime.now(timezone.utc)
    if payload.status == "completed" and flog.food_id:
        nutrients = {
            nr.nutrient_key: nr.amount_per_serving
            for nr in db.query(FoodNutrient).filter(FoodNutrient.food_id == flog.food_id).all()
        }
        flog.nutrients_consumed = nutrients
    elif payload.status == "missed":
        flog.nutrients_consumed = {}

    record_timeline_event(
        db,
        user_id=user.id,
        event_type=f"food_{payload.status}",
        title=f"Meal {payload.status}: {flog.food_name}",
        description=f"Portion: {flog.portion_label or '1 serving'}",
        related_record_id=flog.id,
    )
    db.commit()

    stage = get_current_stage(db, user.id)
    weekly = compute_weekly_analysis(db, user.id, stage)
    return {
        "id": flog.id,
        "status": flog.status,
        "food_id": flog.food_id,
        "nutrients_consumed": flog.nutrients_consumed,
        "weekly_completion_percent": weekly["completion_percent"],
        "suggest_replacement": payload.status == "missed",
    }


@router.get("/weekly-analysis")
def get_weekly_analysis(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    stage = get_current_stage(db, user.id)
    return compute_weekly_analysis(db, user.id, stage)


@router.post("/replacements")
def get_replacements(payload: ReplacementRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    stage = get_current_stage(db, user.id)
    return generate_three_choices(
        db,
        user_id=user.id,
        stage=stage,
        missed_food_log_id=payload.missed_food_log_id,
        original_food_id=payload.original_food_id,
        target_nutrient=payload.target_nutrient,
        exclude_ids=payload.exclude_ids,
        region=user.state or user.city or "Tamil Nadu",
    )


@router.post("/select-replacement")
def select_replacement(payload: SelectReplacementRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    rep = db.query(FoodReplacement).filter(FoodReplacement.id == payload.replacement_id, FoodReplacement.user_id == user.id).first()
    if not rep:
        raise HTTPException(status_code=404, detail="Replacement proposal not found")

    chosen = next((c for c in rep.choices_json if c.get("choice_index") == payload.selected_choice_index), None)
    if not chosen:
        raise HTTPException(status_code=400, detail="Invalid choice index")

    rep.selected_choice_index = payload.selected_choice_index
    rep.selected_food_id = chosen["food_id"]
    rep.applied_to_next_week = True

    # Update upcoming planned meal items that match the missed original food
    if rep.original_food_id:
        upcoming_items = (
            db.query(MealPlanItem)
            .filter(
                MealPlanItem.user_id == user.id,
                MealPlanItem.food_id == rep.original_food_id,
                MealPlanItem.planned_date >= date.today(),
            )
            .all()
        )
        for it in upcoming_items:
            it.food_id = chosen["food_id"]
            it.food_name_en = chosen["name_en"]
            it.food_name_ta = chosen["name_ta"]
            it.portion_label = chosen["portion_label"]
            it.nutrients_json = chosen.get("nutrients", {})
            flog = db.query(FoodLog).filter(FoodLog.meal_plan_item_id == it.id, FoodLog.status == "planned").first()
            if flog:
                flog.food_id = chosen["food_id"]
                flog.food_name = chosen["name_en"]
                flog.portion_label = chosen["portion_label"]

    record_timeline_event(
        db,
        user_id=user.id,
        event_type="food_replaced",
        title=f"Food replacement selected: {chosen['name_en']}",
        description=f"Target nutrient: {rep.target_nutrient} ({chosen['target_amount']} {chosen['unit']})",
        related_record_id=rep.id,
    )
    db.commit()
    return {"applied": True, "selected": chosen, "message": "Your upcoming meal plan and nutrition targets have been updated."}


@router.post("/ask")
def ask_food_assistant(payload: FoodAskRequest, user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    stage = get_current_stage(db, user.id)
    pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    lang = payload.language or user.preferred_language or "en"
    return answer_food_question(payload.question, stage, lang, pref.food_allergies if pref else [])
