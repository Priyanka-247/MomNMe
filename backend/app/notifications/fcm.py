"""Interactive notification engine with FCM push integration and idempotent action handling."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import (
    Appointment,
    FollowupTask,
    FoodLog,
    MedicineAdherenceLog,
    Notification,
    NotificationAction,
    NotificationPreference,
)
from app.services.timeline_service import record_timeline_event

settings = get_settings()


def send_fcm_push_if_configured(db: Session, user_id: str, notification: Notification) -> bool:
    """Send safe lock-screen push via Firebase Cloud Messaging when configured."""
    if not settings.is_fcm_configured:
        return False
    pref = db.query(NotificationPreference).filter(NotificationPreference.user_id == user_id).first()
    if not pref or not pref.push_enabled or not pref.fcm_token:
        return False
    try:
        import firebase_admin
        from firebase_admin import credentials, messaging

        if not firebase_admin._apps:
            cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
            firebase_admin.initialize_app(cred)
        msg = messaging.Message(
            notification=messaging.Notification(
                title="MomNMe!",
                body=notification.safe_lockscreen_body,  # Privacy-safe lockscreen copy
            ),
            data={
                "notification_id": notification.id,
                "type": notification.notification_type,
            },
            token=pref.fcm_token,
        )
        messaging.send(msg)
        return True
    except Exception:
        return False


def create_notification(
    db: Session,
    *,
    user_id: str,
    notification_type: str,
    title: str,
    body: str,
    action_options: Optional[list[dict[str, str]]] = None,
    related_entity_type: Optional[str] = None,
    related_entity_id: Optional[str] = None,
    scheduled_for: Optional[datetime] = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        notification_type=notification_type,
        title=title,
        body=body,
        action_options=action_options or [],
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id,
        scheduled_for=scheduled_for or datetime.now(timezone.utc),
    )
    db.add(notif)
    db.flush()
    send_fcm_push_if_configured(db, user_id, notif)
    return notif


def process_notification_action(
    db: Session,
    *,
    user_id: str,
    notification_id: str,
    action: str,
    idempotency_key: str,
) -> dict[str, Any]:
    """Idempotently handle interactive notification taps across modules."""
    existing = db.query(NotificationAction).filter(NotificationAction.idempotency_key == idempotency_key).first()
    if existing:
        return {
            "duplicate_prevented": True,
            "action_taken": existing.action_taken,
            "result": existing.result_summary,
        }

    notif = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == user_id)
        .first()
    )
    if not notif:
        raise LookupError("Notification not found")

    result: dict[str, Any] = {"notification_id": notification_id, "action": action}

    if notif.notification_type == "food" and notif.related_entity_id:
        flog = db.query(FoodLog).filter(FoodLog.id == notif.related_entity_id, FoodLog.user_id == user_id).first()
        if flog:
            if action == "completed":
                flog.status = "completed"
                flog.logged_at = datetime.now(timezone.utc)
                result["food_status"] = "completed"
                record_timeline_event(
                    db,
                    user_id=user_id,
                    event_type="food_completed",
                    title=f"Completed meal: {flog.food_name}",
                    description="Updated via interactive notification action.",
                    source="notification",
                    related_record_id=flog.id,
                )
            elif action == "missed":
                flog.status = "missed"
                result["food_status"] = "missed"
                result["suggest_replacement"] = True
                record_timeline_event(
                    db,
                    user_id=user_id,
                    event_type="food_missed",
                    title=f"Missed meal: {flog.food_name}",
                    description="3-choice replacement available in Nutrition.",
                    source="notification",
                    related_record_id=flog.id,
                )
            elif action == "later":
                notif.snoozed_until = datetime.now(timezone.utc) + timedelta(minutes=45)
                notif.status = "snoozed"
                result["snoozed_minutes"] = 45

    elif notif.notification_type == "medicine":
        med_name = notif.title.replace("Medicine Reminder:", "").strip() or "Scheduled medicine"
        db.add(MedicineAdherenceLog(user_id=user_id, medicine_name=med_name, status=action))
        record_timeline_event(
            db,
            user_id=user_id,
            event_type="medicine_log",
            title=f"Medicine ({action}): {med_name}",
            source="notification",
            related_record_id=notif.id,
        )
        result["medicine_status"] = action

    elif notif.notification_type == "appointment" and notif.related_entity_id:
        appt = db.query(Appointment).filter(Appointment.id == notif.related_entity_id, Appointment.user_id == user_id).first()
        if appt:
            if action == "attended":
                appt.status = "completed"
                record_timeline_event(
                    db,
                    user_id=user_id,
                    event_type="appointment_completed",
                    title=f"Attended: {appt.title}",
                    source="notification",
                    related_record_id=appt.id,
                )
                result["appointment_status"] = "completed"
            elif action == "missed":
                appt.status = "missed"
                task = FollowupTask(
                    user_id=user_id,
                    appointment_id=appt.id,
                    title=f"Reschedule missed: {appt.title}",
                    description="Automatically created because the appointment reminder was marked Missed.",
                    due_date=date.today() + timedelta(days=2),
                    priority="high",
                    source_event="appointment_missed",
                )
                db.add(task)
                db.flush()
                record_timeline_event(
                    db,
                    user_id=user_id,
                    event_type="appointment_missed",
                    title=f"Missed appointment: {appt.title}",
                    description="Follow-up task created for rescheduling.",
                    source="notification",
                    related_record_id=appt.id,
                )
                result["appointment_status"] = "missed"
                result["followup_task_id"] = task.id
            elif action == "reschedule":
                appt.status = "rescheduled"
                result["appointment_status"] = "rescheduled"

    if action != "later":
        notif.status = "actioned"
        notif.is_read = True

    db.add(
        NotificationAction(
            notification_id=notif.id,
            user_id=user_id,
            action_taken=action,
            idempotency_key=idempotency_key,
            result_summary=result,
        )
    )
    db.commit()
    return {"duplicate_prevented": False, "action_taken": action, "result": result}
