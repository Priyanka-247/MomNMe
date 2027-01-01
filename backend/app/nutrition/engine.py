"""Smart Indian Nutrition Engine: planner, daily tracking, weekly analysis, 3-choice replacement."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models.models import (
    FoodCatalog,
    FoodLog,
    FoodNutrient,
    FoodReplacement,
    MealPlan,
    MealPlanItem,
    NutritionGoal,
    UserPreference,
)
from app.nutrition.food_data import (
    FOOD_SAFETY_FAQ,
    INDIAN_FOOD_CATALOG,
    NUTRIENT_META,
    STAGE_NUTRIENT_TARGETS,
)

DIET_COMPATIBILITY = {
    "vegan": {"vegan"},
    "vegetarian": {"vegan", "vegetarian"},
    "eggetarian": {"vegan", "vegetarian", "eggetarian"},
    "non_vegetarian": {"vegan", "vegetarian", "eggetarian", "non_vegetarian"},
    "other": {"vegan", "vegetarian", "eggetarian", "non_vegetarian"},
}

MEAL_SLOTS = [
    ("breakfast", "08:00"),
    ("mid_morning", "11:00"),
    ("lunch", "13:30"),
    ("evening_snack", "16:30"),
    ("dinner", "20:00"),
]


def seed_food_catalog(db: Session) -> None:
    """Idempotently seed the Indian food catalog and nutrient rows."""
    existing_codes = {r[0] for r in db.query(FoodCatalog.code).all()}
    for item in INDIAN_FOOD_CATALOG:
        if item["code"] in existing_codes:
            continue
        food = FoodCatalog(
            code=item["code"],
            name_en=item["name_en"],
            name_ta=item["name_ta"],
            category=item["category"],
            dietary_type=item["dietary_type"],
            serving_size_label=item["serving_size_label"],
            serving_grams=item["serving_grams"],
            region_tags=item["region_tags"],
            season_tags=item["season_tags"],
            stage_suitability=item["stage_suitability"],
            allergen_tags=item["allergen_tags"],
            caution_note_en=item.get("caution_note_en"),
            caution_note_ta=item.get("caution_note_ta"),
        )
        db.add(food)
        db.flush()
        for nkey, amount in item["nutrients"].items():
            meta = NUTRIENT_META[nkey]
            db.add(
                FoodNutrient(
                    food_id=food.id,
                    nutrient_key=nkey,
                    amount_per_serving=float(amount),
                    unit=meta["unit"],
                )
            )
    db.commit()


def ensure_nutrition_goals(db: Session, user_id: str, stage: str) -> list[NutritionGoal]:
    targets = STAGE_NUTRIENT_TARGETS.get(stage, STAGE_NUTRIENT_TARGETS["pregnancy"])
    existing = {
        g.nutrient_key: g
        for g in db.query(NutritionGoal).filter(NutritionGoal.user_id == user_id, NutritionGoal.stage == stage).all()
    }
    created = False
    for key, target in targets.items():
        if key not in existing:
            g = NutritionGoal(
                user_id=user_id,
                stage=stage,
                nutrient_key=key,
                target_amount=target,
                unit=NUTRIENT_META[key]["unit"],
            )
            db.add(g)
            existing[key] = g
            created = True
    if created:
        db.commit()
    return list(existing.values())


def _food_nutrients_map(db: Session, food_ids: list[str]) -> dict[str, dict[str, float]]:
    if not food_ids:
        return {}
    rows = db.query(FoodNutrient).filter(FoodNutrient.food_id.in_(food_ids)).all()
    out: dict[str, dict[str, float]] = {}
    for r in rows:
        out.setdefault(r.food_id, {})[r.nutrient_key] = r.amount_per_serving
    return out


def _is_food_allowed(food: FoodCatalog, pref: Optional[UserPreference], stage: str) -> bool:
    if stage not in (food.stage_suitability or []):
        return False
    diet = (pref.dietary_preference if pref else "vegetarian") or "vegetarian"
    allowed_types = DIET_COMPATIBILITY.get(diet, DIET_COMPATIBILITY["vegetarian"])
    if food.dietary_type not in allowed_types:
        return False
    allergies = {a.strip().lower() for a in (pref.food_allergies if pref else []) if a}
    food_allergens = {a.strip().lower() for a in (food.allergen_tags or [])}
    if allergies & food_allergens:
        return False
    dislikes = {d.strip().lower() for d in (pref.disliked_foods if pref else []) if d}
    name_l = food.name_en.lower()
    if any(d in name_l for d in dislikes if len(d) >= 3):
        return False
    return True


def _current_season(d: date) -> str:
    m = d.month
    if m in (3, 4, 5, 6):
        return "summer"
    if m in (7, 8, 9, 10):
        return "monsoon"
    return "winter"


def _week_start(d: Optional[date] = None) -> date:
    today = d or date.today()
    return today - timedelta(days=today.weekday())


def generate_weekly_plan(
    db: Session,
    *,
    user_id: str,
    stage: str,
    region: str = "Tamil Nadu",
    week_start: Optional[date] = None,
    force_regenerate: bool = False,
) -> MealPlan:
    seed_food_catalog(db)
    ensure_nutrition_goals(db, user_id, stage)
    ws = _week_start(week_start)

    if not force_regenerate:
        existing = (
            db.query(MealPlan)
            .filter(MealPlan.user_id == user_id, MealPlan.week_start_date == ws, MealPlan.status == "active")
            .first()
        )
        if existing:
            return existing

    pref = db.query(UserPreference).filter(UserPreference.user_id == user_id).first()
    all_foods = db.query(FoodCatalog).all()
    eligible = [f for f in all_foods if _is_food_allowed(f, pref, stage)]
    if not eligible:
        eligible = [f for f in all_foods if f.dietary_type == "vegan"]

    # Prefer foods matching region & current season
    season = _current_season(ws)
    region_l = (region or "tamil nadu").lower()

    def score_food(f: FoodCatalog) -> int:
        s = 0
        if any(region_l in t.lower() or t.lower() in region_l for t in (f.region_tags or [])):
            s += 3
        if season in (f.season_tags or []) or "all" in (f.season_tags or []):
            s += 2
        return s

    eligible.sort(key=score_food, reverse=True)
    nmap = _food_nutrients_map(db, [f.id for f in eligible])

    # Slot-specific candidates
    breakfast_pool = [f for f in eligible if f.category in ("grains", "millets", "protein")] or eligible
    snack_pool = [f for f in eligible if f.category in ("fruit", "nuts_seeds", "pulses", "dairy")] or eligible
    main_pool = [f for f in eligible if f.category in ("leafy_greens", "pulses", "protein", "dairy")] or eligible

    # Archive old active plan for same week if regenerating
    if force_regenerate:
        db.query(MealPlan).filter(MealPlan.user_id == user_id, MealPlan.week_start_date == ws).update({"status": "archived"})

    plan = MealPlan(user_id=user_id, stage=stage, week_start_date=ws, region=region, season=season, status="active")
    db.add(plan)
    db.flush()

    pools = {
        "breakfast": breakfast_pool,
        "mid_morning": snack_pool,
        "lunch": main_pool,
        "evening_snack": snack_pool,
        "dinner": main_pool,
    }
    for day_idx in range(7):
        pdate = ws + timedelta(days=day_idx)
        for slot_idx, (meal_type, suggested_time) in enumerate(MEAL_SLOTS):
            pool = pools[meal_type]
            chosen = pool[(day_idx * 2 + slot_idx) % len(pool)]
            nutrients = nmap.get(chosen.id, {})
            primary = max(nutrients, key=lambda k: nutrients[k] / max(STAGE_NUTRIENT_TARGETS.get(stage, STAGE_NUTRIENT_TARGETS["pregnancy"]).get(k, 1.0), 0.1)) if nutrients else "iron"
            item = MealPlanItem(
                meal_plan_id=plan.id,
                user_id=user_id,
                food_id=chosen.id,
                food_name_en=chosen.name_en,
                food_name_ta=chosen.name_ta,
                day_of_week=day_idx,
                planned_date=pdate,
                meal_type=meal_type,
                suggested_time=suggested_time,
                portion_label=chosen.serving_size_label,
                primary_nutrient=primary,
                nutrients_json=nutrients,
            )
            db.add(item)
            db.flush()
            # Ensure a planned log row exists for easy daily tracking
            db.add(
                FoodLog(
                    user_id=user_id,
                    meal_plan_item_id=item.id,
                    food_id=chosen.id,
                    log_date=pdate,
                    status="planned",
                    food_name=chosen.name_en,
                    portion_label=chosen.serving_size_label,
                    nutrients_consumed={},
                    source="planner",
                )
            )

    db.commit()
    db.refresh(plan)
    return plan


def generate_three_choices(
    db: Session,
    *,
    user_id: str,
    stage: str,
    missed_food_log_id: Optional[str] = None,
    original_food_id: Optional[str] = None,
    target_nutrient: Optional[str] = None,
    exclude_ids: Optional[list[str]] = None,
    region: str = "Tamil Nadu",
) -> dict[str, Any]:
    """Generate EXACTLY 3 choices for a missed food:
    Choice 1: Original missed food.
    Choice 2: Nutritionally suitable alternative #1.
    Choice 3: Nutritionally suitable alternative #2.
    """
    seed_food_catalog(db)
    pref = db.query(UserPreference).filter(UserPreference.user_id == user_id).first()

    orig_food: Optional[FoodCatalog] = None
    if missed_food_log_id:
        flog = db.query(FoodLog).filter(FoodLog.id == missed_food_log_id, FoodLog.user_id == user_id).first()
        if flog and flog.food_id:
            orig_food = db.query(FoodCatalog).filter(FoodCatalog.id == flog.food_id).first()
    if not orig_food and original_food_id:
        orig_food = db.query(FoodCatalog).filter(FoodCatalog.id == original_food_id).first()
    if not orig_food:
        orig_food = db.query(FoodCatalog).filter(FoodCatalog.code == "TN_SPINACH_KEERAI").first() or db.query(FoodCatalog).first()

    all_foods = db.query(FoodCatalog).all()
    nmap = _food_nutrients_map(db, [f.id for f in all_foods])
    orig_nuts = nmap.get(orig_food.id, {}) if orig_food else {}

    if not target_nutrient:
        targets = STAGE_NUTRIENT_TARGETS.get(stage, STAGE_NUTRIENT_TARGETS["pregnancy"])
        target_nutrient = (
            max(orig_nuts, key=lambda k: orig_nuts[k] / max(targets.get(k, 1.0), 0.1))
            if orig_nuts
            else "iron"
        )

    excluded = set(exclude_ids or [])
    if orig_food:
        excluded.add(orig_food.id)

    region_l = (region or "tamil nadu").lower()
    candidates = [
        f
        for f in all_foods
        if f.id not in excluded
        and _is_food_allowed(f, pref, stage)
        and nmap.get(f.id, {}).get(target_nutrient, 0) > 0
    ]
    candidates.sort(
        key=lambda f: (
            nmap.get(f.id, {}).get(target_nutrient, 0)
            * (1.15 if any(region_l in r.lower() for r in (f.region_tags or [])) else 1.0)
        ),
        reverse=True,
    )

    # Ensure we always present 2 alternatives when available
    if len(candidates) < 2:
        fallback = [f for f in all_foods if f.id not in excluded and _is_food_allowed(f, pref, stage)]
        for f in fallback:
            if f not in candidates:
                candidates.append(f)
            if len(candidates) >= 2:
                break

    unit = NUTRIENT_META.get(target_nutrient, {"unit": "unit"})["unit"]
    orig_val = orig_nuts.get(target_nutrient, 0.0)

    def _serialize(food: FoodCatalog, role: str, idx: int) -> dict[str, Any]:
        fn = nmap.get(food.id, {})
        val = fn.get(target_nutrient, 0.0)
        diff = round(val - orig_val, 2)
        return {
            "choice_index": idx,
            "role": role,
            "food_id": food.id,
            "name_en": food.name_en,
            "name_ta": food.name_ta,
            "portion_label": food.serving_size_label,
            "target_nutrient": target_nutrient,
            "target_amount": val,
            "unit": unit,
            "diff_from_original": diff,
            "nutrients": fn,
            "caution_note_en": food.caution_note_en,
            "caution_note_ta": food.caution_note_ta,
            "source_reference": food.source_reference,
        }

    choices = []
    if orig_food:
        choices.append(_serialize(orig_food, "original", 1))
    for i, alt in enumerate(candidates[:2], start=2):
        choices.append(_serialize(alt, "alternative", i))

    rep = FoodReplacement(
        user_id=user_id,
        missed_food_log_id=missed_food_log_id,
        original_food_id=orig_food.id if orig_food else None,
        target_nutrient=target_nutrient,
        choices_json=choices,
    )
    db.add(rep)
    db.commit()
    db.refresh(rep)

    return {
        "replacement_id": rep.id,
        "target_nutrient": target_nutrient,
        "target_label_en": NUTRIENT_META.get(target_nutrient, {}).get("label_en", target_nutrient),
        "target_label_ta": NUTRIENT_META.get(target_nutrient, {}).get("label_ta", target_nutrient),
        "unit": unit,
        "choices": choices,
        "note": "Portion-based comparison using approximate reference composition data (not claimed as clinically identical).",
    }


def compute_weekly_analysis(db: Session, user_id: str, stage: str, week_start: Optional[date] = None) -> dict[str, Any]:
    ws = _week_start(week_start)
    we = ws + timedelta(days=6)
    goals = ensure_nutrition_goals(db, user_id, stage)
    goal_map = {g.nutrient_key: g for g in goals}

    items = (
        db.query(MealPlanItem)
        .filter(MealPlanItem.user_id == user_id, MealPlanItem.planned_date >= ws, MealPlanItem.planned_date <= we)
        .all()
    )
    logs = (
        db.query(FoodLog)
        .filter(FoodLog.user_id == user_id, FoodLog.log_date >= ws, FoodLog.log_date <= we)
        .all()
    )

    total_planned = len(items) if items else len(logs)
    completed_logs = [l for l in logs if l.status == "completed"]
    missed_logs = [l for l in logs if l.status == "missed"]
    completion_pct = round((len(completed_logs) / total_planned) * 100, 1) if total_planned > 0 else 0.0

    # Daily breakdown for Recharts bar chart
    daily: list[dict[str, Any]] = []
    nutrient_totals: dict[str, float] = {k: 0.0 for k in NUTRIENT_META}
    for i in range(7):
        d = ws + timedelta(days=i)
        d_logs = [l for l in logs if l.log_date == d]
        d_comp = sum(1 for l in d_logs if l.status == "completed")
        d_miss = sum(1 for l in d_logs if l.status == "missed")
        d_plan = sum(1 for it in items if it.planned_date == d) or len(d_logs)
        daily.append(
            {
                "date": d.isoformat(),
                "day": d.strftime("%a"),
                "planned": d_plan,
                "completed": d_comp,
                "missed": d_miss,
            }
        )

    for l in completed_logs:
        for k, v in (l.nutrients_consumed or {}).items():
            nutrient_totals[k] = round(nutrient_totals.get(k, 0.0) + float(v), 2)

    # Compare daily average against daily reference goal
    days_elapsed = max(1, min(7, (date.today() - ws).days + 1))
    nutrient_progress: list[dict[str, Any]] = []
    gaps: list[dict[str, Any]] = []
    for k, meta in NUTRIENT_META.items():
        g = goal_map.get(k)
        target_daily = g.target_amount if g else STAGE_NUTRIENT_TARGETS.get(stage, STAGE_NUTRIENT_TARGETS["pregnancy"])[k]
        avg_daily = round(nutrient_totals.get(k, 0.0) / days_elapsed, 2)
        pct = round(min(200.0, (avg_daily / target_daily) * 100), 1) if target_daily > 0 else 0.0
        row = {
            "nutrient_key": k,
            "label_en": meta["label_en"],
            "label_ta": meta["label_ta"],
            "unit": meta["unit"],
            "daily_target": target_daily,
            "weekly_total": round(nutrient_totals.get(k, 0.0), 2),
            "avg_daily": avg_daily,
            "percent_of_reference": pct,
        }
        nutrient_progress.append(row)
        if pct < 70:
            gaps.append(row)

    missed_items = [
        {"log_id": l.id, "food_id": l.food_id, "food_name": l.food_name, "date": l.log_date.isoformat()}
        for l in missed_logs
    ]

    return {
        "week_start": ws.isoformat(),
        "week_end": we.isoformat(),
        "total_planned": total_planned,
        "total_completed": len(completed_logs),
        "total_missed": len(missed_logs),
        "completion_percent": completion_pct,
        "daily_breakdown": daily,
        "nutrient_progress": nutrient_progress,
        "gaps": gaps,
        "missed_items": missed_items,
        "clinical_note": "Meal completion percentage tracks adherence to your schedule and is NOT a measure of clinical nutritional adequacy.",
    }


def answer_food_question(question: str, stage: str, language: str = "en", allergies: Optional[list[str]] = None) -> dict[str, Any]:
    q_l = question.lower()
    for entry in FOOD_SAFETY_FAQ:
        if any(kw.lower() in q_l for kw in entry["keywords"]):
            ans = entry["ta"] if language == "ta" else entry["en"]
            if allergies:
                allergy_note = (
                    f"\n\nஉங்கள் பதிவு செய்யப்பட்ட ஒவ்வாமைகள்: {', '.join(allergies)}."
                    if language == "ta"
                    else f"\n\nReminder — your saved food allergies: {', '.join(allergies)}. Always check ingredients."
                )
                ans += allergy_note
            return {"answer": ans, "source": "MomNMe! Reviewed Indian Food Safety Reference", "stage": stage}
    default_en = (
        f"For the {stage.replace('_', ' ')} stage, focus on freshly cooked, balanced Indian meals rich in iron, calcium, folate, and protein while respecting your food allergies and any doctor-prescribed diet. "
        "For personalized questions about specific items or medical conditions, please ask your healthcare provider or configure Gemini AI for deeper Q&A."
    )
    default_ta = (
        "உங்கள் தற்போதைய நிலைக்கு இரும்புச்சத்து, கால்சியம், ஃபோலேட் மற்றும் புரதம் நிறைந்த புதிதாகச் சமைத்த சமச்சீர் இந்திய உணவுகளைத் தேர்ந்தெடுக்கவும். "
        "குறிப்பிட்ட உணவுப் பாதுகாப்பு சந்தேகங்களுக்கு உங்கள் மருத்துவரிடம் ஆலோசிக்கவும்."
    )
    return {
        "answer": default_ta if language == "ta" else default_en,
        "source": "MomNMe! General Food Guidance",
        "stage": stage,
    }
