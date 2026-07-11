from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import OutboxEvent


def enqueue_outbox(
    db: Session,
    *,
    user_id: str | None,
    event_type: str,
    entity_type: str,
    entity_id: str,
    payload: dict[str, object] | None = None,
) -> OutboxEvent:
    event = OutboxEvent(
        id=str(uuid4()),
        user_id=user_id,
        event_type=event_type,
        entity_type=entity_type,
        entity_id=entity_id,
        payload_json=payload or {},
        status="pending",
    )
    db.add(event)
    db.flush()
    return event


def process_outbox_once(db: Session, *, limit: int = 20) -> int:
    """Process demo integration events without pretending a real core system exists.

    The transaction/document writes are already durable. This worker models the
    separately delivered internal event and makes its status observable in Lab.
    """

    events = list(
        db.scalars(
            select(OutboxEvent)
            .where(OutboxEvent.status == "pending")
            .order_by(OutboxEvent.created_at)
            .limit(limit)
        ).all()
    )
    now = datetime.now(UTC)
    for event in events:
        event.attempts += 1
        event.status = "processed"
        event.processed_at = now
        event.last_error = None
    if events:
        db.commit()
    return len(events)
