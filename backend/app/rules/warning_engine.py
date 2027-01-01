"""Deterministic, clinician-reviewable medical warning rule engine.

IMPORTANT: Gemini AI may explain outputs from this engine in simple Tamil or English,
but must NEVER override this rule engine or claim a user is medically safe.
Every rule carries rule_id, version, clinical_source, review_date, and recommended actions.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List, Optional


@dataclass(frozen=True)
class WarningRule:
    rule_id: str
    version: str
    applicable_stages: tuple[str, ...]
    keywords: tuple[str, ...]
    min_severity: int
    severity: str  # informational | monitor | contact_professional | urgent
    title_en: str
    title_ta: str
    action_en: str
    action_ta: str
    clinical_source: str
    review_date: str


SEVERITY_ORDER = {
    "informational": 1,
    "monitor": 2,
    "contact_professional": 3,
    "urgent": 4,
}


# Clinician-reviewable structured warning rule catalog (Version 1.0)
WARNING_RULES: tuple[WarningRule, ...] = (
    WarningRule(
        rule_id="PREG-URG-001",
        version="1.0",
        applicable_stages=("pregnancy",),
        keywords=("bleeding", "vaginal bleeding", "spotting heavy", "ரத்தப்போக்கு", "இரத்தப்போக்கு"),
        min_severity=1,
        severity="urgent",
        title_en="Vaginal Bleeding During Pregnancy",
        title_ta="கர்ப்ப காலத்தில் ரத்தப்போக்கு",
        action_en="Seek urgent medical attention at your nearest obstetric hospital or emergency department right away. Call 108 (India Emergency) if bleeding is heavy or accompanied by dizziness or severe pain.",
        action_ta="உடனடியாக அருகிலுள்ள மகப்பேறு மருத்துவமனை அல்லது அவசர சிகிச்சைப் பிரிவை அணுகவும். அதிக ரத்தப்போக்கு, தலைச்சுற்றல் அல்லது கடுமையான வலி இருந்தால் 108 ஐ அழைக்கவும்.",
        clinical_source="MoHFW India / WHO Antenatal Care Danger Signs Reference (Review required before clinical launch)",
        review_date="2027-01-01",
    ),
    WarningRule(
        rule_id="PREG-URG-002",
        version="1.0",
        applicable_stages=("pregnancy",),
        keywords=("fetal movement", "baby not moving", "reduced movement", "no movement", "குழந்தை அசைவு"),
        min_severity=1,
        severity="urgent",
        title_en="Reduced or Absent Fetal Movement",
        title_ta="குழந்தையின் அசைவு குறைதல்",
        action_en="Contact your obstetrician or maternity unit immediately for assessment. Do not wait until the next scheduled visit.",
        action_ta="உடனடியாக உங்கள் மகப்பேறு மருத்துவர் அல்லது மருத்துவமனையைத் தொடர்பு கொண்டு பரிசோதிக்கவும். அடுத்த வருகைக்காகக் காத்திருக்க வேண்டாம்.",
        clinical_source="WHO / FOGSI Maternal Care Reference (Review required)",
        review_date="2027-01-01",
    ),
    WarningRule(
        rule_id="PREG-URG-003",
        version="1.0",
        applicable_stages=("pregnancy", "postpartum"),
        keywords=("chest pain", "breathlessness", "shortness of breath", "seizure", "convulsion", "fainting", "vision blur", "blurred vision", "மார்பு வலி", "மூச்சுத் திணறல்", "மயக்கம்"),
        min_severity=1,
        severity="urgent",
        title_en="Severe Systemic Warning Sign",
        title_ta="அவசர எச்சரிக்கை அறிகுறி",
        action_en="Seek emergency medical care immediately (Call 108 in India). Do not rely on chat responses for urgent symptoms.",
        action_ta="உடனடியாக அவசர மருத்துவ உதவியை நாடவும் (108 ஐ அழைக்கவும்). அவசர அறிகுறிகளுக்கு உரையாடலை நம்பியிருக்க வேண்டாம்.",
        clinical_source="MoHFW Maternal Emergency Reference (Review required)",
        review_date="2027-01-01",
    ),
    WarningRule(
        rule_id="POST-URG-001",
        version="1.0",
        applicable_stages=("postpartum",),
        keywords=("heavy bleeding", "soaking pad", "blood clot", "excessive bleeding", "அதிக ரத்தப்போக்கு"),
        min_severity=2,
        severity="urgent",
        title_en="Heavy Postpartum Bleeding",
        title_ta="பிரசவத்திற்குப் பிந்தைய அதிக ரத்தப்போக்கு",
        action_en="Seek urgent obstetric care immediately, especially if soaking a pad in under an hour or feeling faint.",
        action_ta="உடனடியாக அவசர மகப்பேறு சிகிச்சையைப் பெறவும்; குறிப்பாக ஒரு மணி நேரத்திற்குள் பேட் நனைந்தால் அல்லது மயக்கம் ஏற்பட்டால் 108 ஐ அழைக்கவும்.",
        clinical_source="WHO Postnatal Care Danger Signs (Review required)",
        review_date="2027-01-01",
    ),
    WarningRule(
        rule_id="POST-URG-002",
        version="1.0",
        applicable_stages=("postpartum",),
        keywords=("self harm", "hurt myself", "want to die", "suicidal", "harm baby", "தற்கொலை", "என்னை காயப்படுத்த"),
        min_severity=1,
        severity="urgent",
        title_en="Immediate Emotional Support Needed",
        title_ta="உடனடி மனநல ஆதரவு தேவை",
        action_en="Please reach out right now to a trusted person nearby and call India's Tele-MANAS helpline at 14416 (or 1-800-891-4416) or 108 for immediate support. You are not alone.",
        action_ta="தயவுசெய்து உடனடியாக அருகிலுள்ள நம்பிக்கைக்குரியவரிடம் பேசுங்கள் மற்றும் Tele-MANAS உதவி எண் 14416 (அல்லது 108) ஐ அழைக்கவும். நீங்கள் தனியாக இல்லை.",
        clinical_source="MoHFW Tele-MANAS / Postpartum Safety Protocol (Review required)",
        review_date="2027-01-01",
    ),
    WarningRule(
        rule_id="PREG-PRO-001",
        version="1.0",
        applicable_stages=("pregnancy", "postpartum"),
        keywords=("headache", "swelling", "edema", "face swelling", "தலைவலி", "வீக்கம்"),
        min_severity=4,
        severity="contact_professional",
        title_en="Severe Headache or Significant Swelling",
        title_ta="கடுமையான தலைவலி அல்லது வீக்கம்",
        action_en="Contact your obstetrician promptly to check blood pressure and urine protein if appropriate.",
        action_ta="ரத்த அழுத்தம் மற்றும் தேவையான பரிசோதனைகளுக்காக விரைவில் உங்கள் மருத்துவரைத் தொடர்பு கொள்ளவும்.",
        clinical_source="WHO Antenatal Preeclampsia Screening Reference (Review required)",
        review_date="2027-01-01",
    ),
    WarningRule(
        rule_id="ALL-PRO-001",
        version="1.0",
        applicable_stages=("pre_pregnancy", "pregnancy", "postpartum"),
        keywords=("fever", "high temperature", "chills", "காய்ச்சல்", "குளிர்"),
        min_severity=3,
        severity="contact_professional",
        title_en="Moderate or High Fever",
        title_ta="காய்ச்சல் அறிகுறி",
        action_en="Contact your healthcare professional for evaluation and temperature monitoring guidance. Stay hydrated while awaiting advice.",
        action_ta="மதிப்பீட்டிற்கு உங்கள் மருத்துவரைத் தொடர்பு கொள்ளவும். ஆலோசனைக்காகக் காத்திருக்கும்போது போதுமான நீர் அருந்தவும்.",
        clinical_source="General Maternal Safety Reference (Review required)",
        review_date="2027-01-01",
    ),
    WarningRule(
        rule_id="PREG-PRO-002",
        version="1.0",
        applicable_stages=("pregnancy", "postpartum"),
        keywords=("abdominal pain", "severe cramp", "stomach pain", "வயிற்று வலி", "கடுமையான வலி"),
        min_severity=4,
        severity="contact_professional",
        title_en="Significant Abdominal Pain or Cramping",
        title_ta="அதிக வயிற்று வலி",
        action_en="Contact your healthcare provider promptly. If pain is sudden, severe, or paired with bleeding or fever, seek urgent care.",
        action_ta="விரைவில் உங்கள் மருத்துவரைத் தொடர்பு கொள்ளவும். திடீர், கடுமையான வலி அல்லது ரத்தப்போக்கு/காய்ச்சலுடன் இருந்தால் அவசர சிகிச்சைக்குச் செல்லவும்.",
        clinical_source="MoHFW Maternal Reference (Review required)",
        review_date="2027-01-01",
    ),
    WarningRule(
        rule_id="ALL-PRO-002",
        version="1.0",
        applicable_stages=("pre_pregnancy", "pregnancy", "postpartum"),
        keywords=("vomiting", "persistent vomiting", "dehydration", "வாந்தி"),
        min_severity=4,
        severity="contact_professional",
        title_en="Frequent or Severe Vomiting",
        title_ta="அதிக வாந்தி",
        action_en="Contact your doctor promptly if unable to keep fluids down or showing signs of dehydration.",
        action_ta="நீர் அருந்த முடியவில்லை என்றால் அல்லது நீர்ச்சத்து குறைபாடு அறிகுறிகள் இருந்தால் விரைவில் மருத்துவரைத் தொடர்பு கொள்ளவும்.",
        clinical_source="General Maternal Reference (Review required)",
        review_date="2027-01-01",
    ),
    WarningRule(
        rule_id="PREG-MON-001",
        version="1.0",
        applicable_stages=("pre_pregnancy", "pregnancy", "postpartum"),
        keywords=("nausea", "fatigue", "tiredness", "back pain", "cramps", "swelling", "குமட்டல்", "சோர்வு", "முதுகு வலி"),
        min_severity=2,
        severity="monitor",
        title_en="Common Symptom — Monitor & Track Changes",
        title_ta="பொதுவான அறிகுறி — கண்காணிக்கவும்",
        action_en="Continue tracking intensity, frequency, and duration. Rest, hydrate, and mention persistent or worsening symptoms at your next checkup.",
        action_ta="தீவிரம், அதிர்வெண் மற்றும் கால அளவைத் தொடர்ந்து பதிவு செய்யவும். ஓய்வெடுக்கவும், நீர் அருந்தவும், அறிகுறி தொடர்ந்தால் அல்லது அதிகரித்தால் மருத்துவரிடம் தெரிவிக்கவும்.",
        clinical_source="MomNMe! General Wellness Tracking Reference (Review required)",
        review_date="2027-01-01",
    ),
)


def evaluate_symptom(
    *,
    stage: str,
    symptom_name: str,
    severity_score: int,
    duration_hours: Optional[float] = None,
    notes: Optional[str] = None,
    previous_records: Optional[List[dict[str, Any]]] = None,
) -> dict[str, Any]:
    """Deterministically evaluate a recorded symptom against the rule catalog and history."""
    haystack = f"{symptom_name} {notes or ''}".lower()
    matched: Optional[WarningRule] = None

    for rule in WARNING_RULES:
        if stage not in rule.applicable_stages:
            continue
        if severity_score < rule.min_severity:
            continue
        if any(kw.lower() in haystack for kw in rule.keywords):
            if matched is None or SEVERITY_ORDER[rule.severity] > SEVERITY_ORDER[matched.severity]:
                matched = rule

    # Trend comparison with prior matching entries
    prev = previous_records or []
    same_prev = [
        p for p in prev if symptom_name.lower() in str(p.get("symptom_name", "")).lower()
    ]
    if same_prev:
        avg_prev = sum(p.get("severity_score", 0) for p in same_prev) / len(same_prev)
        count = len(same_prev)
        if severity_score > avg_prev + 0.5:
            change_summary = f"Intensity increased compared to your previous average ({avg_prev:.1f}/5 across {count} prior logs)."
        elif severity_score < avg_prev - 0.5:
            change_summary = f"Intensity is lower than your previous average ({avg_prev:.1f}/5 across {count} prior logs)."
        else:
            change_summary = f"Similar intensity to your previous {count} log(s) (average {avg_prev:.1f}/5)."
        historical_pattern = f"Recorded {count + 1} time(s) recently including today."
    else:
        change_summary = "First recorded instance of this symptom in your recent history."
        historical_pattern = "No prior matching entries found."

    if matched:
        concern_level = matched.severity
        # Escalate monitor -> contact_professional if recurring rapidly (>=3 prior) or long duration (>=48h)
        if concern_level == "monitor" and (len(same_prev) >= 3 or (duration_hours and duration_hours >= 48)):
            concern_level = "contact_professional"
            action_en = (
                f"{matched.action_en} Because this symptom has persisted or recurred multiple times, "
                "please schedule a review with your healthcare professional."
            )
            action_ta = (
                f"{matched.action_ta} இந்த அறிகுறி பல முறை தொடர்ந்துள்ளதால், "
                "உங்கள் மருத்துவரை அணுகி ஆலோசனை பெறவும்."
            )
        else:
            action_en = matched.action_en
            action_ta = matched.action_ta
        return {
            "matched_rule_id": matched.rule_id,
            "rule_version": matched.version,
            "concern_level": concern_level,
            "title_en": matched.title_en,
            "title_ta": matched.title_ta,
            "recommended_action_en": action_en,
            "recommended_action_ta": action_ta,
            "historical_pattern": historical_pattern,
            "change_summary": change_summary,
            "clinical_source": matched.clinical_source,
            "review_date": matched.review_date,
            "disclaimer": "Deterministic rule-based guidance only — not a medical diagnosis. Absence of an alert does not confirm medical safety.",
        }

    # Default informational / monitor based on severity alone
    if severity_score >= 4:
        return {
            "matched_rule_id": "GEN-SEV-001",
            "rule_version": "1.0",
            "concern_level": "contact_professional",
            "title_en": "High-Intensity Symptom Logged",
            "title_ta": "அதிக தீவிர அறிகுறி பதிவு செய்யப்பட்டது",
            "recommended_action_en": "Because you rated this symptom 4/5 or higher, please contact your healthcare professional for appropriate clinical advice.",
            "recommended_action_ta": "இந்த அறிகுறியின் தீவிரம் அதிகமாக உள்ளதால், தகுந்த மருத்துவ ஆலோசனைக்கு உங்கள் மருத்துவரைத் தொடர்பு கொள்ளவும்.",
            "historical_pattern": historical_pattern,
            "change_summary": change_summary,
            "clinical_source": "MomNMe! General Severity Escalation Rule (Review required)",
            "review_date": "2027-01-01",
            "disclaimer": "Deterministic rule-based guidance only — not a medical diagnosis. Absence of an alert does not confirm medical safety.",
        }

    return {
        "matched_rule_id": "GEN-INFO-001",
        "rule_version": "1.0",
        "concern_level": "informational",
        "title_en": "Symptom Recorded",
        "title_ta": "அறிகுறி பதிவு செய்யப்பட்டது",
        "recommended_action_en": "Your observation is saved to your Health Timeline. Continue monitoring and seek medical care if symptoms worsen or feel concerning.",
        "recommended_action_ta": "உங்கள் பதிவு ஆரோக்கிய காலவரிசையில் சேமிக்கப்பட்டது. அறிகுறி அதிகரித்தால் மருத்துவ ஆலோசனை பெறவும்.",
        "historical_pattern": historical_pattern,
        "change_summary": change_summary,
        "clinical_source": "MomNMe! Symptom Logging Rule (Review required)",
        "review_date": "2027-01-01",
        "disclaimer": "Deterministic rule-based guidance only — not a medical diagnosis. Absence of an alert does not confirm medical safety.",
    }
