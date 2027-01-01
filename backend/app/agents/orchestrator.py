"""Central Stage-Aware Gemini AI Orchestrator with typed user-scoped tools and safety guardrails."""
from __future__ import annotations

from typing import Any, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import (
    AIToolAuditLog,
    Appointment,
    BabyProfile,
    DocumentExtraction,
    FollowupTask,
    MedicalDocument,
    SymptomRecord,
    UserPreference,
    UserProfile,
)
from app.nutrition.engine import answer_food_question, compute_weekly_analysis, ensure_nutrition_goals
from app.rules.warning_engine import evaluate_symptom
from app.services.timeline_service import get_current_stage

settings = get_settings()

SYSTEM_SAFETY_PROMPT = """You are MomNMe!, a warm, calm, evidence-informed maternal and newborn healthcare support assistant for Indian families.
Rules you MUST ALWAYS follow:
1. Respond in the requested language (Tamil 'ta' or English 'en').
2. Know the user's maternal stage and ONLY reference the authorized user context provided below.
3. NEVER diagnose diseases, prescribe medicine, change medication dosage, guarantee pregnancy outcomes, or claim a user is medically safe.
4. NEVER override deterministic warning rules from the Python rule engine. If an urgent warning flag is present, prominently advise immediate medical care (108 in India / Tele-MANAS 14416 for mental health distress).
5. Clearly distinguish user-entered logs from verified medical instructions.
6. When a document extraction is partial/empty, explicitly say it is incomplete/unreadable — never fabricate prescriptions or test results.
7. Keep responses concise, supportive, practical, and culturally grounded in Indian foods and care schedules.
"""


def _collect_authorized_context(
    db: Session,
    user: UserProfile,
    conversation_id: Optional[str],
    message: str,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Invoke validated, user-scoped read tools and log each tool call in ai_tool_logs."""
    tools_used: list[dict[str, Any]] = []
    stage = get_current_stage(db, user.id)
    msg_l = message.lower()

    def _log_tool(name: str, args: dict[str, Any]):
        db.add(
            AIToolAuditLog(
                conversation_id=conversation_id,
                user_id=user.id,
                tool_name=name,
                input_args=args,
                status="ok",
            )
        )
        tools_used.append({"tool": name, "status": "ok"})

    pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    _log_tool("get_user_stage", {"stage": stage})
    _log_tool("get_health_profile", {"scope": "own"})

    ctx: dict[str, Any] = {
        "stage": stage,
        "name": user.full_name or "Mother",
        "city": user.city or "Tamil Nadu",
        "blood_group": user.blood_group or "Unknown",
        "conditions": user.previous_conditions or [],
        "diet": pref.dietary_preference if pref else "vegetarian",
        "allergies": pref.food_allergies if pref else [],
        "dislikes": pref.disliked_foods if pref else [],
    }

    # Retrieve only relevant records
    if any(k in msg_l for k in ("symptom", "pain", "bleed", "fever", "nausea", "headache", "feel", "அறிகுறி", "வலி", "காய்ச்சல்", "வாந்தி")):
        recent_syms = (
            db.query(SymptomRecord)
            .filter(SymptomRecord.user_id == user.id)
            .order_by(SymptomRecord.recorded_at.desc())
            .limit(6)
            .all()
        )
        ctx["recent_symptoms"] = [
            {"name": s.symptom_name, "severity": s.severity_score, "at": s.recorded_at.isoformat()[:16]}
            for s in recent_syms
        ]
        _log_tool("get_recent_symptoms", {"limit": 6})

    if any(k in msg_l for k in ("food", "eat", "iron", "nutrition", "meal", "papaya", "coffee", "diet", "spinach", "உணவு", "இரும்பு", "பப்பாளி", "காபி", "சாப்பிட")):
        goals = ensure_nutrition_goals(db, user.id, stage)
        weekly = compute_weekly_analysis(db, user.id, stage)
        ctx["nutrition_summary"] = {
            "completion_percent": weekly["completion_percent"],
            "gaps": [g["label_en"] for g in weekly["gaps"][:4]],
            "goals": {g.nutrient_key: f"{g.target_amount} {g.unit}" for g in goals},
        }
        _log_tool("get_nutrition_goals", {"stage": stage})
        _log_tool("get_food_schedule", {"week_start": weekly["week_start"]})

    if any(k in msg_l for k in ("prescription", "report", "scan", "document", "doctor", "lab", "மருந்து", "அறிக்கை", "ஸ்கேன்")):
        docs = (
            db.query(MedicalDocument)
            .filter(MedicalDocument.user_id == user.id)
            .order_by(MedicalDocument.created_at.desc())
            .limit(5)
            .all()
        )
        doc_items = []
        for d in docs:
            ext = db.query(DocumentExtraction).filter(DocumentExtraction.document_id == d.id, DocumentExtraction.user_id == user.id).first()
            doc_items.append(
                {
                    "title": d.title,
                    "type": d.document_type,
                    "date": d.document_date.isoformat() if d.document_date else None,
                    "extraction_status": d.extraction_status,
                    "snippet": (ext.summary if ext else "No extraction available")[:280],
                }
            )
        ctx["medical_documents"] = doc_items
        _log_tool("get_medical_documents", {"limit": 5})

    if any(k in msg_l for k in ("appointment", "visit", "checkup", "follow", "next", "மருத்துவமனை", "பரிசோதனை", "அடுத்த")):
        appts = (
            db.query(Appointment)
            .filter(Appointment.user_id == user.id)
            .order_by(Appointment.scheduled_date.asc())
            .limit(6)
            .all()
        )
        gaps = db.query(FollowupTask).filter(FollowupTask.user_id == user.id, FollowupTask.status == "open").count()
        ctx["appointments"] = [
            {"title": a.title, "date": a.scheduled_date.isoformat(), "status": a.status, "doctor": a.doctor_name}
            for a in appts
        ]
        ctx["open_followup_tasks"] = gaps
        _log_tool("get_appointments", {"limit": 6})
        _log_tool("get_followup_gaps", {"open_count": gaps})

    if stage == "postpartum" or any(k in msg_l for k in ("baby", "feed", "milk", "sleep", "vaccine", "diaper", "குழந்தை", "தாய்ப்பால்", "தடுப்பூசி")):
        babies = db.query(BabyProfile).filter(BabyProfile.user_id == user.id).all()
        ctx["babies"] = [
            {"name": b.name, "dob": b.date_of_birth.isoformat(), "birth_weight_kg": b.birth_weight_kg}
            for b in babies
        ]
        _log_tool("get_baby_health_records", {"count": len(babies)})

    db.commit()
    return ctx, tools_used


def run_ai_orchestrator(
    db: Session,
    *,
    user: UserProfile,
    message: str,
    language: str = "en",
    conversation_id: Optional[str] = None,
) -> dict[str, Any]:
    """Orchestrate safety rule check + authorized context tools + Gemini (or grounded fallback)."""
    stage = get_current_stage(db, user.id)
    ctx, tools_used = _collect_authorized_context(db, user, conversation_id, message)

    # Always run deterministic warning engine first! Gemini must NEVER override it.
    rule_eval = evaluate_symptom(
        stage=stage,
        symptom_name=message[:120],
        severity_score=4 if any(w in message.lower() for w in ("severe", "heavy", "urgent", "intense", "அதிக", "கடுமை")) else 2,
        notes=message,
    )
    safety_flags: list[str] = []
    if rule_eval["concern_level"] in ("urgent", "contact_professional"):
        safety_flags.append(rule_eval["concern_level"])

    # Try Google Gemini SDK if configured
    if settings.is_gemini_configured:
        try:
            from google import genai

            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            prompt = (
                f"{SYSTEM_SAFETY_PROMPT}\n\n"
                f"Preferred language: {'Tamil' if language == 'ta' else 'English'}\n"
                f"Authorized user context: {ctx}\n"
                f"Rule engine assessment (cannot override): {rule_eval['concern_level']} — {rule_eval['recommended_action_en']}\n\n"
                f"User message: {message}"
            )
            resp = client.models.generate_content(model=settings.GEMINI_MODEL, contents=prompt)
            text = (resp.text or "").strip()
            if text:
                if rule_eval["concern_level"] == "urgent":
                    prefix = rule_eval["recommended_action_ta"] if language == "ta" else rule_eval["recommended_action_en"]
                    text = f"⚠️ **Urgent Safety Notice:** {prefix}\n\n{text}"
                return {
                    "reply": text,
                    "engine": settings.GEMINI_MODEL,
                    "stage": stage,
                    "tool_calls": tools_used,
                    "safety_flags": safety_flags,
                    "warning_rule": rule_eval if safety_flags else None,
                }
        except Exception:
            pass

    # Grounded deterministic fallback when GEMINI_API_KEY is not configured yet
    reply = _build_grounded_fallback(message, ctx, rule_eval, language)
    return {
        "reply": reply,
        "engine": "momnme_grounded_rules (set GEMINI_API_KEY for full Gemini responses)",
        "stage": stage,
        "tool_calls": tools_used,
        "safety_flags": safety_flags,
        "warning_rule": rule_eval if safety_flags else None,
    }


def _build_grounded_fallback(message: str, ctx: dict[str, Any], rule_eval: dict[str, Any], language: str) -> str:
    msg_l = message.lower()
    stage_label = ctx["stage"].replace("_", " ").title()
    parts: list[str] = []

    if rule_eval["concern_level"] == "urgent":
        parts.append(
            f"⚠️ **{rule_eval['title_ta'] if language == 'ta' else rule_eval['title_en']}**\n"
            f"{rule_eval['recommended_action_ta'] if language == 'ta' else rule_eval['recommended_action_en']}"
        )
    elif rule_eval["concern_level"] == "contact_professional":
        parts.append(
            f"🔔 **{rule_eval['title_ta'] if language == 'ta' else rule_eval['title_en']}**\n"
            f"{rule_eval['recommended_action_ta'] if language == 'ta' else rule_eval['recommended_action_en']}"
        )

    if any(k in msg_l for k in ("food", "eat", "papaya", "coffee", "iron", "nutrition", "avoid", "breastfeeding", "உணவு", "பப்பாளி", "காபி", "இரும்பு")):
        faq = answer_food_question(message, ctx["stage"], language, ctx.get("allergies"))
        parts.append(faq["answer"])
        if "nutrition_summary" in ctx:
            ns = ctx["nutrition_summary"]
            if language == "ta":
                parts.append(f"உங்கள் வாராந்திர உணவுப் பதிவு நிறைவு: {ns['completion_percent']}%.")
            else:
                parts.append(f"Your current weekly meal adherence is {ns['completion_percent']}% (note: adherence is separate from clinical adequacy).")

    if "medical_documents" in ctx:
        docs = ctx["medical_documents"]
        if docs:
            lines = [f"- **{d['title']}** ({d['type']}, {d['date'] or 'no date'}, status: {d['extraction_status']}): {d['snippet']}" for d in docs[:3]]
            header = "உங்கள் அங்கீகரிக்கப்பட்ட ஆவணங்கள்:" if language == "ta" else "Your authorized medical documents:"
            parts.append(f"{header}\n" + "\n".join(lines))
        else:
            parts.append(
                "இதுவரை எந்த மருத்துவ ஆவணமும் பதிவேற்றப்படவில்லை."
                if language == "ta"
                else "No medical documents have been uploaded yet. Upload prescriptions or lab reports in Health Support to summarize them here."
            )

    if "appointments" in ctx:
        appts = ctx["appointments"]
        if appts:
            next_a = appts[0]
            if language == "ta":
                parts.append(f"அடுத்த சந்திப்பு: **{next_a['title']}** ({next_a['date']}, நிலை: {next_a['status']}). திறந்த தொடர் பணிகள்: {ctx.get('open_followup_tasks', 0)}.")
            else:
                parts.append(f"Next recorded appointment: **{next_a['title']}** on {next_a['date']} (status: {next_a['status']}). Open follow-up tasks: {ctx.get('open_followup_tasks', 0)}.")
        else:
            parts.append("No appointments scheduled yet. You can add appointments under Health Support.")

    if not parts:
        if language == "ta":
            parts.append(
                f"வணக்கம் {ctx['name']}! உங்கள் தற்போதைய நிலை: **{stage_label}**. "
                "உணவுப் பாதுகாப்பு, அறிகுறி வழிகாட்டுதல், மருத்துவ ஆவணங்கள் அல்லது சந்திப்புகள் பற்றி என்னிடம் கேளுங்கள்."
            )
        else:
            parts.append(
                f"Hello {ctx['name']}! I see you are in the **{stage_label}** stage in {ctx['city']} "
                f"(diet: {ctx['diet']}). Ask me about Indian foods, symptoms, upcoming appointments, or your uploaded medical documents."
            )

    parts.append(
        "_குறிப்பு: முழுமையான Gemini AI உரையாடலுக்கு `GEMINI_API_KEY` ஐ `.env` கோப்பில் அமைக்கவும். இது மருத்துவக் கண்டறிதல் அல்ல._"
        if language == "ta"
        else "_Note: Responses are grounded in your MomNMe! records and rule engine (configure `GEMINI_API_KEY` for full Gemini synthesis). Not a medical diagnosis._"
    )
    return "\n\n".join(parts)
