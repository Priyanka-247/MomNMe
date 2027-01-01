"""Clinician-reviewable educational references: Indian immunization schedule, milestones,
pregnancy week guide, baby names, original soothing stories, and EPDS screening metadata."""
from __future__ import annotations

from typing import Any

# Simplified Indian Universal Immunization Programme (UIP) / IAP reference template
# Clinician review required before individual medical scheduling.
INDIAN_IMMUNIZATION_SCHEDULE: list[dict[str, Any]] = [
    {"vaccine_name": "BCG", "age_label": "At Birth", "offset_days": 0},
    {"vaccine_name": "Hepatitis B (Birth Dose)", "age_label": "At Birth", "offset_days": 0},
    {"vaccine_name": "OPV-0", "age_label": "At Birth", "offset_days": 0},
    {"vaccine_name": "OPV-1 + Pentavalent-1 + Rotavirus-1 + fIPV-1", "age_label": "6 Weeks", "offset_days": 42},
    {"vaccine_name": "OPV-2 + Pentavalent-2 + Rotavirus-2", "age_label": "10 Weeks", "offset_days": 70},
    {"vaccine_name": "OPV-3 + Pentavalent-3 + Rotavirus-3 + fIPV-2", "age_label": "14 Weeks", "offset_days": 98},
    {"vaccine_name": "MR-1 (Measles-Rubella) + Vitamin A", "age_label": "9 Months", "offset_days": 270},
    {"vaccine_name": "DPT Booster-1 + MR-2 + OPV Booster", "age_label": "16–24 Months", "offset_days": 480},
]

DEFAULT_BABY_MILESTONES: list[dict[str, str]] = [
    {"category": "motor", "milestone_name": "Lifts head briefly during tummy time", "expected_age_range": "1–2 months"},
    {"category": "motor", "milestone_name": "Steady head control", "expected_age_range": "3–4 months"},
    {"category": "motor", "milestone_name": "Rolls from tummy to back", "expected_age_range": "4–6 months"},
    {"category": "motor", "milestone_name": "Sits with little or no support", "expected_age_range": "6–8 months"},
    {"category": "motor", "milestone_name": "Crawls or scoots", "expected_age_range": "7–10 months"},
    {"category": "motor", "milestone_name": "Takes first independent steps", "expected_age_range": "12–15 months"},
    {"category": "communication", "milestone_name": "Turns toward familiar sounds", "expected_age_range": "1–3 months"},
    {"category": "communication", "milestone_name": "Coos and makes vowel sounds", "expected_age_range": "2–4 months"},
    {"category": "communication", "milestone_name": "Babbles (ba-ba, ma-ma)", "expected_age_range": "6–8 months"},
    {"category": "communication", "milestone_name": "Recognizes own name and familiar voices", "expected_age_range": "6–9 months"},
    {"category": "communication", "milestone_name": "Says first meaningful words", "expected_age_range": "11–14 months"},
    {"category": "social", "milestone_name": "Makes brief eye contact", "expected_age_range": "0–2 months"},
    {"category": "social", "milestone_name": "Smiles socially at caregivers", "expected_age_range": "2–3 months"},
    {"category": "social", "milestone_name": "Laughs and enjoys peek-a-boo", "expected_age_range": "4–6 months"},
    {"category": "social", "milestone_name": "Waves bye-bye / responds socially", "expected_age_range": "9–12 months"},
]

PREGNANCY_WEEK_HIGHLIGHTS: dict[int, dict[str, str]] = {
    4: {"size_en": "Poppy seed", "development_en": "Implantation and early neural development begin.", "development_ta": "ஆரம்ப கரு வளர்ச்சி தொடங்குகிறது.", "questions_en": "Confirm prenatal folic acid dosage and schedule your first antenatal visit."},
    8: {"size_en": "Raspberry", "development_en": "Major organs and tiny limb buds start forming.", "development_ta": "முக்கிய உறுப்புகள் மற்றும் கை, கால் மொட்டுகள் உருவாகத் தொடங்குகின்றன.", "questions_en": "Ask about early blood tests, thyroid screening, and managing nausea."},
    12: {"size_en": "Lime", "development_en": "First trimester nears completion; placenta takes over key hormone roles.", "development_ta": "முதல் மூன்று மாதங்கள் நிறைவடைகின்றன; நஞ்சுக்கொடி முக்கிய பங்கு வகிக்கிறது.", "questions_en": "Discuss NT scan timing and balanced iron/folate nutrition."},
    16: {"size_en": "Avocado", "development_en": "Bones continue strengthening and hearing organs begin developing.", "development_ta": "எலும்புகள் வலுப்பெற்று கேட்கும் திறன் உருவாகத் தொடங்குகிறது.", "questions_en": "Check calcium, vitamin D intake, and second-trimester checkup dates."},
    20: {"size_en": "Banana", "development_en": "Halfway milestone; anatomy (anomaly) scan is typically scheduled around this window.", "development_ta": "பாதி பயணம் நிறைவு; வழக்கமான ஸ்கேன் பரிசோதனை காலம்.", "questions_en": "Ask your obstetrician about your anomaly scan report and fetal movements."},
    24: {"size_en": "Corn cob", "development_en": "Lungs keep maturing and sleep-wake cycles emerge.", "development_ta": "நுரையீரல் வளர்ச்சி மற்றும் தூக்க சுழற்சி உருவாகிறது.", "questions_en": "Discuss glucose screening (GDM test) and iron levels."},
    28: {"size_en": "Eggplant", "development_en": "Third trimester begins; baby blinks and gains healthy fat stores.", "development_ta": "மூன்றாம் மூன்று மாதங்கள் தொடக்கம்; குழந்தை ஆரோக்கியமாக எடை கூடுகிறது.", "questions_en": "Ask about Td/Tdap vaccination timing and fetal kick monitoring."},
    32: {"size_en": "Squash", "development_en": "Growth accelerates and baby practices breathing movements.", "development_ta": "வளர்ச்சி வேகமடைகிறது; சுவாச அசைவுகளைப் பயிற்சி செய்கிறது.", "questions_en": "Review blood pressure checks, swelling watch signs, and birth plan."},
    36: {"size_en": "Papaya (size comparison only)", "development_en": "Baby prepares for birth position; checkups become more frequent.", "development_ta": "குழந்தை பிரசவ நிலைக்குத் தயாராகிறது; மருத்துவப் பரிசோதனைகள் அதிகரிக்கும்.", "questions_en": "Confirm hospital bag checklist and labor warning signs."},
    40: {"size_en": "Small watermelon", "development_en": "Full term window — stay closely connected with your maternity care team.", "development_ta": "முழு வளர்ச்சி காலம் — மருத்துவக் குழுவுடன் தொடர்ந்து தொடர்பில் இருங்கள்.", "questions_en": "Discuss when to proceed to hospital for contractions or water breaking."},
}

def get_pregnancy_week_info(week: int) -> dict[str, Any]:
    clamped = max(4, min(40, week))
    nearest = min(PREGNANCY_WEEK_HIGHLIGHTS.keys(), key=lambda w: abs(w - clamped))
    trimester = 1 if week <= 12 else (2 if week <= 27 else 3)
    info = PREGNANCY_WEEK_HIGHLIGHTS[nearest]
    return {
        "week": week,
        "trimester": trimester,
        "reference_milestone_week": nearest,
        **info,
        "note": "Educational reference only; individual fetal growth varies and should be reviewed with your obstetrician.",
    }


BABY_NAMES_CATALOG: list[dict[str, str]] = [
    {"name": "Aadhavan", "meaning": "Sun, bright light", "origin": "Tamil", "gender": "Boy", "style": "Traditional"},
    {"name": "Yazhini", "meaning": "Melodious like the harp (Yazh)", "origin": "Tamil", "gender": "Girl", "style": "Traditional"},
    {"name": "Iniyan", "meaning": "Sweet, gentle, kind", "origin": "Tamil", "gender": "Boy", "style": "Modern"},
    {"name": "Nila", "meaning": "Moonlight", "origin": "Tamil", "gender": "Girl", "style": "Modern"},
    {"name": "Kayal", "meaning": "Graceful fish / lake", "origin": "Tamil", "gender": "Girl", "style": "Traditional"},
    {"name": "Arjun", "meaning": "Bright, clear, steadfast", "origin": "Indian", "gender": "Boy", "style": "Traditional"},
    {"name": "Ananya", "meaning": "Unique, incomparable", "origin": "Indian", "gender": "Girl", "style": "Modern"},
    {"name": "Vihaan", "meaning": "Dawn, new beginning", "origin": "Indian", "gender": "Boy", "style": "Modern"},
    {"name": "Meera", "meaning": "Devoted, peaceful", "origin": "Indian", "gender": "Girl", "style": "Traditional"},
    {"name": "Aadhya", "meaning": "First, primal energy", "origin": "Indian", "gender": "Girl", "style": "Modern"},
    {"name": "Kavin", "meaning": "Handsome, graceful", "origin": "Tamil", "gender": "Boy", "style": "Modern"},
    {"name": "Magizh", "meaning": "Joy, happiness", "origin": "Tamil", "gender": "Neutral", "style": "Modern"},
]

ORIGINAL_STORIES_AND_LULLABIES: list[dict[str, str]] = [
    {
        "id": "story-moon-boat",
        "title_en": "The Little Moon Boat",
        "title_ta": "சின்ன நிலாப் படகு",
        "type": "Bedtime Story",
        "body_en": "Soft breeze moves across the quiet jasmine garden. A tiny silver moon boat floats gently through warm clouds, carrying sweet dreams, calm breaths, and cozy sleep straight to our little star. Good night, little one, safe and loved.",
        "body_ta": "மல்லிகைத் தோட்டத்தின் மீது மென்மையான காற்று வீசுகிறது. சின்ன வெள்ளி நிலாப் படகு அமைதியான மேகங்களில் மிதந்து, இனிய கனவுகளையும் அமைதியான தூக்கத்தையும் நம் செல்லக்குழந்தைக்குக் கொண்டு வருகிறது. இனிய இரவு, செல்லமே.",
    },
    {
        "id": "lullaby-gentle-humming",
        "title_en": "Gentle Breeze Lullaby (Original)",
        "title_ta": "தென்றல் தாலாட்டு (புதிய பாடல்)",
        "type": "Original Lullaby",
        "body_en": "Hush now, little blossom, stars begin to glow.\nWarm arms hold you safely, soft and calm and slow.\nListen to the night breeze whispering your name,\nDream of sunny mornings and gentle smiling rain.",
        "body_ta": "ஆராரோ ஆரிரரோ, செல்லமே உறங்காயோ,\nதென்றலும் பாடுதம்மா, விண்மீனும் சிரிக்குதம்மா.\nஅம்மாவின் அரவணைப்பில் அமைதியாகத் தூங்கிடுவாய்,\nகாலைச் சூரியனைக் கனவுகளில் கண்டிடுவாய்.",
    },
]

SAFE_SLEEP_AND_PARENTING_GUIDES: list[dict[str, str]] = [
    {
        "category": "Safe Sleep",
        "title_en": "Back to Sleep Every Time",
        "title_ta": "எப்போதும் முதுகில் படுக்க வைத்தல்",
        "summary_en": "Always place baby on their back on a firm, flat mattress without loose pillows, soft toys, or heavy blankets to support safe infant sleep.",
        "summary_ta": "குழந்தையை எப்போதும் தட்டையான, உறுதியான மெத்தையில் முதுகில் படுக்க வைக்கவும். தளர்வான தலையணைகள் அல்லது மென்மையான பொம்மைகளைத் தொட்டிலில் வைக்க வேண்டாம்.",
    },
    {
        "category": "Feeding",
        "title_en": "Responsive Feeding Cues",
        "title_ta": "பசி அறிகுறிகளை அறிதல்",
        "summary_en": "Early hunger cues include rooting, lip smacking, and bringing hands to mouth. Crying is often a later cue.",
        "summary_ta": "உதடுகளை அசைப்பது, கைகளை வாயில் வைப்பது ஆகியவை ஆரம்பப் பசி அறிகுறிகள் ஆகும்.",
    },
    {
        "category": "When to Call a Pediatrician",
        "title_en": "Newborn Warning Signs",
        "title_ta": "குழந்தை மருத்துவரை எப்போது அணுகுவது",
        "summary_en": "Seek urgent pediatric care for fever (≥38°C in young infants), fast/labored breathing, poor feeding, unusual lethargy, persistent vomiting, or very few wet diapers.",
        "summary_ta": "காய்ச்சல் (≥38°C), மூச்சுத் திணறல், பால் குடிக்க மறுப்பது, அதிக சோர்வு, தொடர் வாந்தி அல்லது சிறுநீர் குறைவாகப் போவது இருந்தால் உடனடியாக மருத்துவரை அணுகவும்.",
    },
]

EPDS_QUESTIONS: list[dict[str, Any]] = [
    {"id": 1, "en": "I have been able to laugh and see the funny side of things", "ta": "என்னால் சிரித்து மகிழ்ச்சியான பக்கத்தைப் பார்க்க முடிகிறது", "reverse": False},
    {"id": 2, "en": "I have looked forward with enjoyment to things", "ta": "வரும் நாட்களை மகிழ்ச்சியுடன் எதிர்நோக்குகிறேன்", "reverse": False},
    {"id": 3, "en": "I have blamed myself unnecessarily when things went wrong", "ta": "தவறு நடந்தபோது தேவையில்லாமல் என்னைக் குற்றம் சாட்டினேன்", "reverse": True},
    {"id": 4, "en": "I have been anxious or worried for no good reason", "ta": "காரணமின்றி கவலை அல்லது பதற்றம் அடைந்தேன்", "reverse": True},
    {"id": 5, "en": "I have felt scared or panicky for no very good reason", "ta": "காரணமின்றி பயம் அல்லது அதிர்ச்சி உணர்ந்தேன்", "reverse": True},
    {"id": 6, "en": "Things have been getting on top of me", "ta": "சூழ்நிலைகள் என்னை மிகுதியாகச் சோர்வடையச் செய்கின்றன", "reverse": True},
    {"id": 7, "en": "I have been so unhappy that I have had difficulty sleeping", "ta": "மிகுந்த சோகத்தால் தூங்குவதில் சிரமம் இருந்தது", "reverse": True},
    {"id": 8, "en": "I have felt sad or miserable", "ta": "நான் மிகவும் சோகமாக உணர்ந்தேன்", "reverse": True},
    {"id": 9, "en": "I have been so unhappy that I have been crying", "ta": "அதிக சோகத்தால் அழுதேன்", "reverse": True},
    {"id": 10, "en": "The thought of harming myself has occurred to me", "ta": "என்னைக் காயப்படுத்திக்கொள்ளும் எண்ணம் ஏற்பட்டது", "reverse": True},
]

WHO_GROWTH_MEDIAN_REF: dict[str, list[dict[str, float]]] = {
    "weight_kg": [
        {"month": 0, "median": 3.3},
        {"month": 1, "median": 4.3},
        {"month": 2, "median": 5.3},
        {"month": 3, "median": 6.1},
        {"month": 6, "median": 7.6},
        {"month": 9, "median": 8.6},
        {"month": 12, "median": 9.3},
    ],
    "length_cm": [
        {"month": 0, "median": 49.5},
        {"month": 1, "median": 54.0},
        {"month": 2, "median": 57.5},
        {"month": 3, "median": 60.5},
        {"month": 6, "median": 66.5},
        {"month": 9, "median": 71.0},
        {"month": 12, "median": 74.8},
    ],
}
