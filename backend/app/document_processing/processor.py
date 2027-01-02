"""Private medical document validation, storage, PyMuPDF extraction, and Doctor-Ready PDF export."""
from __future__ import annotations

import io
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from app.core.config import get_settings

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/webp",
    "text/plain",
}

settings = get_settings()


def validate_upload(mime_type: str, size_bytes: int) -> None:
    if mime_type not in ALLOWED_MIME_TYPES:
        raise ValueError(f"Unsupported file type '{mime_type}'. Allowed: PDF, JPEG, PNG, WEBP, TXT.")
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if size_bytes <= 0:
        raise ValueError("Uploaded file is empty.")
    if size_bytes > max_bytes:
        raise ValueError(f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB} MB.")


def _supabase_storage_headers(content_type: Optional[str] = None) -> dict[str, str]:
    headers = {
        "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
        "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
    }
    if content_type:
        headers["Content-Type"] = content_type
    return headers


def save_private_file(user_id: str, filename: str, content: bytes, mime_type: str) -> tuple[str, str]:
    """Save file to private Supabase Storage via REST API, otherwise private local disk."""
    safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", filename)[:100]
    storage_key = f"{user_id}/{uuid.uuid4().hex}_{safe_name}"

    if settings.SUPABASE_URL and settings.SUPABASE_SERVICE_ROLE_KEY:
        try:
            import httpx

            url = f"{settings.SUPABASE_URL}/storage/v1/object/{settings.SUPABASE_STORAGE_BUCKET}/{storage_key}"
            headers = _supabase_storage_headers(mime_type)
            headers["x-upsert"] = "false"
            res = httpx.post(url, headers=headers, content=content, timeout=20)
            if res.status_code in (200, 201):
                return "supabase_storage", storage_key
        except Exception:
            pass

    target = Path(settings.PRIVATE_STORAGE_DIR) / storage_key
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    return "local_private", storage_key


def read_private_file(storage_backend: str, storage_path: str) -> bytes:
    if storage_backend == "supabase_storage" and settings.SUPABASE_URL and settings.SUPABASE_SERVICE_ROLE_KEY:
        import httpx

        url = f"{settings.SUPABASE_URL}/storage/v1/object/authenticated/{settings.SUPABASE_STORAGE_BUCKET}/{storage_path}"
        res = httpx.get(url, headers=_supabase_storage_headers(), timeout=20)
        if res.status_code == 404:
            raise FileNotFoundError("Document file not found")
        res.raise_for_status()
        return res.content

    full_path = (Path(settings.PRIVATE_STORAGE_DIR) / storage_path).resolve()
    base_dir = Path(settings.PRIVATE_STORAGE_DIR).resolve()
    if base_dir not in full_path.parents:
        raise PermissionError("Invalid storage path")
    if not full_path.exists():
        raise FileNotFoundError("Document file not found")
    return full_path.read_bytes()


def delete_private_file(storage_backend: str, storage_path: str) -> None:
    try:
        if storage_backend == "supabase_storage" and settings.SUPABASE_URL and settings.SUPABASE_SERVICE_ROLE_KEY:
            import httpx

            url = f"{settings.SUPABASE_URL}/storage/v1/object/{settings.SUPABASE_STORAGE_BUCKET}"
            httpx.request("DELETE", url, headers=_supabase_storage_headers("application/json"), json={"prefixes": [storage_path]}, timeout=15)
            return
        full_path = (Path(settings.PRIVATE_STORAGE_DIR) / storage_path).resolve()
        if full_path.exists():
            full_path.unlink()
    except Exception:
        pass


def extract_document_content(content: bytes, mime_type: str, filename: str) -> dict[str, Any]:
    """Extract text/metadata using PyMuPDF (PDF) or Pillow (images). Honest about unreadable scans."""
    if mime_type == "text/plain":
        text = content.decode("utf-8", errors="ignore").strip()
        return {
            "status": "completed" if text else "unreadable",
            "extracted_text": text[:15000],
            "summary": _quick_summary(text),
            "key_fields": _extract_key_fields(text),
            "engine": "text_utf8",
            "confidence_note": "Plain text extraction. Review before relying on medical details.",
        }

    if mime_type == "application/pdf":
        try:
            import fitz  # PyMuPDF

            doc = fitz.open(stream=content, filetype="pdf")
            pages = [page.get_text("text") for page in doc]
            text = "\n".join(pages).strip()
            page_count = len(doc)
            doc.close()
            if text:
                return {
                    "status": "completed",
                    "extracted_text": text[:20000],
                    "summary": _quick_summary(text),
                    "key_fields": {**_extract_key_fields(text), "pages": page_count},
                    "engine": "pymupdf",
                    "confidence_note": "Text extracted automatically from PDF. Always compare against the original document.",
                }
            return {
                "status": "partial",
                "extracted_text": "",
                "summary": f"PDF contains {page_count} page(s) with no embedded text layer (likely a scanned image).",
                "key_fields": {"pages": page_count},
                "engine": "pymupdf",
                "confidence_note": "Scanned PDF detected — OCR is recommended to read handwritten/scanned content. Do not treat blank text as empty results.",
            }
        except Exception as exc:
            return {
                "status": "partial",
                "extracted_text": "",
                "summary": f"File stored securely; PDF text extractor unavailable ({type(exc).__name__}).",
                "key_fields": {"filename": filename},
                "engine": "pymupdf_unavailable",
                "confidence_note": "Install PyMuPDF (pymupdf) for automatic PDF text extraction.",
            }

    if mime_type.startswith("image/"):
        try:
            from PIL import Image

            img = Image.open(io.BytesIO(content))
            meta = {"width": img.width, "height": img.height, "format": img.format, "mode": img.mode}
            return {
                "status": "partial",
                "extracted_text": "",
                "summary": f"Medical image stored securely ({img.width}x{img.height} {img.format}). Configure OCR/Gemini Vision to extract handwritten notes.",
                "key_fields": meta,
                "engine": "pillow_metadata",
                "confidence_note": "Image metadata extracted only. Handwritten prescriptions require clinician or OCR verification.",
            }
        except Exception as exc:
            return {
                "status": "unreadable",
                "extracted_text": "",
                "summary": f"Could not inspect image ({type(exc).__name__}).",
                "key_fields": {},
                "engine": "pillow_error",
                "confidence_note": "Document may be unreadable. Please re-upload a clearer image.",
            }

    return {
        "status": "unreadable",
        "extracted_text": "",
        "summary": "Unsupported extractor type.",
        "key_fields": {},
        "engine": "none",
        "confidence_note": "No extraction performed.",
    }


def _quick_summary(text: str) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return "No readable text found."
    return clean[:320] + ("..." if len(clean) > 320 else "")


def _extract_key_fields(text: str) -> dict[str, Any]:
    dates = re.findall(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b", text)
    bp = re.findall(r"\b\d{2,3}/\d{2,3}\s*(?:mmHg)?\b", text, flags=re.I)
    hb = re.findall(r"\b(?:hb|hemoglobin)\s*[:=-]?\s*(\d{1,2}\.?\d?)\b", text, flags=re.I)
    return {
        "detected_dates": list(dict.fromkeys(dates))[:5],
        "detected_bp": bp[:3],
        "detected_hb": hb[:3],
    }


def generate_doctor_summary_pdf(summary: dict[str, Any]) -> bytes:
    """Render a clean, structured Doctor-Ready PDF summary using ReportLab."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.6 * cm, bottomMargin=1.6 * cm)
    styles = getSampleStyleSheet()

    teal = colors.HexColor("#00a8b5")
    ink = colors.HexColor("#0f2c33")
    soft = colors.HexColor("#eef7f6")

    h1 = ParagraphStyle("H1", parent=styles["Heading1"], textColor=teal, fontSize=18, spaceAfter=4)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], textColor=ink, fontSize=12, spaceBefore=12, spaceAfter=5)
    body = ParagraphStyle("Body", parent=styles["Normal"], textColor=ink, fontSize=9.5, leading=13)
    muted = ParagraphStyle("Muted", parent=styles["Normal"], textColor=colors.HexColor("#6b8185"), fontSize=8, leading=11)

    story = [
        Paragraph("MomNMe! — Doctor-Ready Health Summary", h1),
        Paragraph(
            f"Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')} | Distinguishes user-entered logs from clinician-confirmed records.",
            muted,
        ),
        Spacer(1, 8),
    ]

    p = summary.get("patient", {})
    prof_rows = [
        ["Patient Name", str(p.get("full_name") or "—"), "Maternal Stage", str(p.get("stage", "—")).replace("_", " ").title()],
        ["Location", str(p.get("city") or "—"), "Blood Group", str(p.get("blood_group") or "Unknown")],
        ["Diet", str(p.get("dietary_preference") or "—"), "Allergies", ", ".join(p.get("food_allergies") or []) or "None listed"],
    ]
    tbl = Table(prof_rows, colWidths=[3.2 * cm, 5.2 * cm, 3.2 * cm, 5.2 * cm])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), soft),
                ("BACKGROUND", (2, 0), (2, -1), soft),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d3e5e5")),
                ("FONTSIZE", (0, 0), (-1, -1), 8.8),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(tbl)

    # Recent Symptoms
    story.append(Paragraph("Recent Symptoms & Rule-Engine Assessments (User-Entered)", h2))
    syms = summary.get("symptoms", [])
    if syms:
        srows = [["Date", "Symptom", "Severity", "Concern Level"]]
        for s in syms[:10]:
            srows.append([str(s.get("date", ""))[:10], s.get("symptom_name", ""), f"{s.get('severity_score', '')}/5", str(s.get("concern_level", "informational")).replace("_", " ").title()])
        st = Table(srows, colWidths=[3.2 * cm, 6.6 * cm, 2.5 * cm, 4.5 * cm])
        st.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), teal), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d3e5e5")), ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("PADDING", (0, 0), (-1, -1), 4)]))
        story.append(st)
    else:
        story.append(Paragraph("No symptoms recorded in this period.", body))

    # Nutrition Summary
    story.append(Paragraph("Nutrition Adherence Overview (Not Clinical Adequacy)", h2))
    nut = summary.get("nutrition", {})
    story.append(
        Paragraph(
            f"Weekly planned items: {nut.get('total_planned', 0)} | Completed: {nut.get('total_completed', 0)} | Missed: {nut.get('total_missed', 0)} | Adherence: {nut.get('completion_percent', 0)}%",
            body,
        )
    )

    # Appointments
    story.append(Paragraph("Appointments & Follow-up Status", h2))
    appts = summary.get("appointments", [])
    if appts:
        arows = [["Date", "Appointment", "Doctor", "Status"]]
        for a in appts[:10]:
            arows.append([str(a.get("scheduled_date", "")), a.get("title", ""), a.get("doctor_name") or "—", str(a.get("status", "")).title()])
        at = Table(arows, colWidths=[2.8 * cm, 7.0 * cm, 4.2 * cm, 2.8 * cm])
        at.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), teal), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d3e5e5")), ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("PADDING", (0, 0), (-1, -1), 4)]))
        story.append(at)
    else:
        story.append(Paragraph("No appointments recorded yet.", body))

    # Uploaded documents
    story.append(Paragraph("Uploaded Medical Records", h2))
    docs = summary.get("documents", [])
    if docs:
        for d in docs[:10]:
            story.append(Paragraph(f"• {d.get('title')} ({d.get('document_type')}, {d.get('document_date') or 'date N/A'}) — [{d.get('verification_status', 'user_uploaded')}]", body))
    else:
        story.append(Paragraph("No medical documents uploaded yet.", body))

    # Babies
    babies = summary.get("babies", [])
    if babies:
        story.append(Paragraph("Baby Profiles & Health Overview", h2))
        for b in babies:
            story.append(Paragraph(f"• {b.get('name')} — DOB: {b.get('date_of_birth')}, Birth weight: {b.get('birth_weight_kg') or '—'} kg", body))

    story.append(Spacer(1, 14))
    story.append(
        Paragraph(
            "Disclaimer: This summary combines user-entered tracking logs and uploaded documents for discussion with a qualified healthcare professional. Automated summaries and rule checks are not diagnoses.",
            muted,
        )
    )
    doc.build(story)
    return buf.getvalue()
