"""End-to-end backend tests covering MomNMe! user journeys, warning engine,
3-choice food replacement, idempotent notifications, partner RLS isolation, and stage transitions."""
from __future__ import annotations

import os
import tempfile
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(tempfile.gettempdir(), 'momnme_test.db').replace(os.sep, '/')}"

from app.core.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def _register(client: TestClient, email: str, role: str = "mother") -> str:
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword123!", "full_name": "Priya", "role": role},
    )
    assert r.status_code == 201, r.text
    return r.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_full_maternal_journeys():
    with TestClient(app) as client:
        # 1. Health check
        assert client.get("/health").status_code == 200

        # 2. Register mother + onboard During Pregnancy
        token = _register(client, "priya@example.com")
        h = _headers(token)
        onb = client.post(
            "/api/v1/profile/onboarding",
            headers=h,
            json={
                "stage": "pregnancy",
                "current_week": 20,
                "fetus_count": "one",
                "profile": {
                    "full_name": "Priya Lakshmi",
                    "city": "Chennai",
                    "state": "Tamil Nadu",
                    "preferred_language": "en",
                    "dietary_preference": "vegetarian",
                    "food_allergies": ["peanuts"],
                    "blood_group": "O+",
                },
            },
        )
        assert onb.status_code == 200, onb.text
        assert onb.json()["stage"] == "pregnancy"

        # 3. Dashboard loads real DB data
        dash = client.get("/api/v1/dashboard", headers=h).json()
        assert dash["stage"] == "pregnancy"
        assert dash["stage_data"]["current_week"] == 20

        # 4. Daily meal completion + missed meal 3-choice replacement
        daily = client.get("/api/v1/nutrition/daily", headers=h).json()
        assert len(daily["items"]) >= 3
        first_log = daily["items"][0]["log_id"]
        second_log = daily["items"][1]["log_id"]

        u1 = client.put(f"/api/v1/nutrition/log/{first_log}", headers=h, json={"status": "completed"})
        assert u1.status_code == 200
        assert u1.json()["weekly_completion_percent"] > 0

        u2 = client.put(f"/api/v1/nutrition/log/{second_log}", headers=h, json={"status": "missed"})
        assert u2.status_code == 200 and u2.json()["suggest_replacement"] is True

        rep = client.post("/api/v1/nutrition/replacements", headers=h, json={"missed_food_log_id": second_log})
        assert rep.status_code == 200
        choices = rep.json()["choices"]
        assert len(choices) == 3
        sel = client.post(
            "/api/v1/nutrition/select-replacement",
            headers=h,
            json={"replacement_id": rep.json()["replacement_id"], "selected_choice_index": 2},
        )
        assert sel.status_code == 200 and sel.json()["applied"] is True

        # 5. Urgent pregnancy symptom triggers deterministic rule engine
        sym = client.post(
            "/api/v1/symptoms",
            headers=h,
            json={"symptom_name": "vaginal bleeding", "severity_score": 3, "input_mode": "text"},
        )
        assert sym.status_code == 200
        assert sym.json()["assessment"]["concern_level"] == "urgent"
        assert sym.json()["assessment"]["matched_rule_id"] == "PREG-URG-001"

        # 6. Missed appointment generates follow-up task
        ap = client.post(
            "/api/v1/appointments",
            headers=h,
            json={"title": "Anomaly Scan", "appointment_type": "scan", "scheduled_date": date.today().isoformat()},
        )
        appt_id = ap.json()["id"]
        missed = client.post(f"/api/v1/appointments/{appt_id}/missed", headers=h)
        assert missed.status_code == 200 and missed.json()["followup_task_id"]

        # 7. Idempotent notification action prevents duplicate updates
        notifs = client.get("/api/v1/notifications", headers=h).json()["notifications"]
        nid = notifs[0]["id"]
        a1 = client.post("/api/v1/notifications/action", headers=h, json={"notification_id": nid, "action": "attended", "idempotency_key": "idem-001"})
        a2 = client.post("/api/v1/notifications/action", headers=h, json={"notification_id": nid, "action": "attended", "idempotency_key": "idem-001"})
        assert a1.json()["duplicate_prevented"] is False
        assert a2.json()["duplicate_prevented"] is True

        # 8. Upload text medical report & verify owner isolation
        up = client.post(
            "/api/v1/medical-documents/upload",
            headers=h,
            files={"file": ("cbc.txt", b"Hemoglobin: 11.4 g/dL Blood pressure: 116/76 mmHg Date: 01/01/2027", "text/plain")},
            data={"title": "CBC Report", "document_type": "lab_report"},
        )
        assert up.status_code == 200
        doc_id = up.json()["id"]

        # Another user cannot read Priya's document
        other_token = _register(client, "stranger@example.com")
        assert client.get(f"/api/v1/medical-documents/{doc_id}", headers=_headers(other_token)).status_code == 404

        # 9. Partner invitation requires approval & hides private documents
        inv = client.post("/api/v1/partner/invitation", headers=h).json()
        partner_token = _register(client, "karthik@example.com", role="partner")
        ph = _headers(partner_token)
        join = client.post("/api/v1/partner/join", headers=ph, json={"referral_code": inv["referral_code"]})
        assert join.status_code == 200 and join.json()["status"] == "pending"
        # Before approval -> forbidden
        assert client.get("/api/v1/partner/dashboard", headers=ph).status_code == 403
        # Approve
        rel_id = join.json()["relationship_id"]
        assert client.post("/api/v1/partner/approve", headers=h, json={"relationship_id": rel_id, "decision": "approved"}).status_code == 200
        pdash = client.get("/api/v1/partner/dashboard", headers=ph).json()
        assert pdash["private_data_hidden"] is True
        assert "medical_documents" not in pdash

        # 10. Transition Pregnancy -> Postpartum preserving history
        tr = client.put(
            "/api/v1/profile/stage",
            headers=h,
            json={"new_stage": "postpartum", "delivery_date": (date.today() - timedelta(days=10)).isoformat(), "baby_name": "Nila"},
        )
        assert tr.status_code == 200 and tr.json()["history_preserved"] is True
        babies = client.get("/api/v1/babies", headers=h).json()
        assert len(babies) == 1 and babies[0]["name"] == "Nila"
        assert len(babies[0]["vaccinations"]) >= 5

        # 11. Doctor-ready PDF renders real PDF bytes
        pdf = client.get("/api/v1/doctor-summary/pdf", headers=h)
        assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")

        # 12. Timeline captures cross-module events
        tl = client.get("/api/v1/timeline", headers=h).json()
        assert len(tl) >= 5
