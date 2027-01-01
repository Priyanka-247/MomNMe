"""Central Health Timeline & Outbox Event Service."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models.models import DomainEventOutbox, HealthTimelineEvent, MaternalStage


def get_current_stage(db: Session, user_id: str) -> str:
    row = (
        db.query(MaternalStage)
        .filter(MaternalStage.user_id == user_id, MaternalStage.is_current.is_(True))
        .order_by(MaternalStage.started_at.desc())
        .first()
    )
    return row.stage if row else "pregnancy"


def record_timeline_event(
    db: Session,
    *,
    user_id: str,
    event_type: str,
    title: str,
    description: Optional[str] = None,
    stage: Optional[str] = None,
    subject_type: str = "mother",
    baby_id: Optional[str] = None,
    source: str = "app",
    related_record_id: Optional[str] = None,
    event_at: Optional[datetime] = None,
    metadata: Optional[dict[str, Any]] = None,
    emit_outbox: bool = True,
) -> HealthTimelineEvent:
    resolved_stage = stage or get_current_stage(db, user_id)
    ev = HealthTimelineEvent(
        user_id=user_id,
        subject_type=subject_type,
        baby_id=baby_id,
        stage=resolved_stage,
        event_type=event_type,
        title=title,
        description=description,
        event_at=event_at or datetime.now(timezone.utc),
        source=source,
        related_record_id=related_record_id,
        metadata_json=metadata or {},
    )
    db.add(ev)
    if emit_outbox:
        db.add(
            DomainEventOutbox(
                user_id=user_id,
                event_type=event_type,
                payload={
                    "title": title,
                    "subject_type": subject_type,
                    "related_record_id": related_record_id,
                    "stage": resolved_stage,
                },
                processed_at=datetime.now(timezone.utc),
            )
        )
    return ev
