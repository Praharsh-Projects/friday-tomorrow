from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal, cast

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Document, Notice, SupportCase, Transaction

ActionType = Literal["document", "notice", "transaction", "case"]
ActionPriority = Literal["high", "medium", "low"]


class ActionItemValue(BaseModel):
    id: str
    type: ActionType
    priority: ActionPriority
    title: str
    description: str
    action_path: str
    due_at: datetime | None = None


class ActionCenterValue(BaseModel):
    items: list[ActionItemValue]
    total: int
    high_priority_count: int


def build_action_center(
    db: Session,
    *,
    user_id: str,
    language: Literal["sv", "en"],
) -> ActionCenterValue:
    ranked: list[tuple[int, ActionItemValue]] = []

    documents = db.scalars(
        select(Document)
        .where(
            Document.user_id == user_id,
            Document.requires_acknowledgement.is_(True),
            Document.acknowledged_at.is_(None),
        )
        .order_by(Document.published_at.desc())
    ).all()
    for document in documents:
        ranked.append(
            (
                10,
                ActionItemValue(
                    id=f"document:{document.id}",
                    type="document",
                    priority="high",
                    title=(
                        f"Bekräfta {document.title}"
                        if language == "sv"
                        else f"Acknowledge {document.title}"
                    ),
                    description=(
                        "Läs villkoren och spara ditt kvitto."
                        if language == "sv"
                        else "Read the terms and save your receipt."
                    ),
                    action_path=f"/documents/{document.id}",
                    due_at=_utc(document.published_at),
                ),
            )
        )

    notices = db.scalars(
        select(Notice).where(Notice.user_id == user_id).order_by(Notice.published_at.desc())
    ).all()
    for notice in notices:
        if notice.acknowledgement_required and notice.acknowledged_at is None:
            rank, priority = 20, "high"
            description = (
                "Viktigt meddelande väntar på din bekräftelse."
                if language == "sv"
                else "An important notice is waiting for acknowledgement."
            )
        elif notice.read_at is None:
            rank, priority = 50, "medium"
            description = "Nytt i din inkorg." if language == "sv" else "New in your inbox."
        else:
            continue
        ranked.append(
            (
                rank,
                ActionItemValue(
                    id=f"notice:{notice.id}",
                    type="notice",
                    priority=cast(ActionPriority, priority),
                    title=notice.title,
                    description=description,
                    action_path=f"/notices/{notice.id}",
                    due_at=_utc(notice.published_at),
                ),
            )
        )

    transactions = db.scalars(
        select(Transaction)
        .where(Transaction.user_id == user_id, Transaction.status == "pending")
        .order_by(Transaction.created_at.desc())
    ).all()
    for transaction in transactions:
        ranked.append(
            (
                30,
                ActionItemValue(
                    id=f"transaction:{transaction.id}",
                    type="transaction",
                    priority="medium",
                    title=(
                        "Kommande extra amortering"
                        if language == "sv"
                        else "Upcoming extra mortgage payment"
                    ),
                    description=(
                        "Granska eller avbryt innan den behandlas."
                        if language == "sv"
                        else "Review or cancel it before processing."
                    ),
                    action_path=f"/transactions/{transaction.id}",
                    due_at=_utc(transaction.scheduled_for or transaction.created_at),
                ),
            )
        )

    cases = db.scalars(
        select(SupportCase)
        .where(
            SupportCase.user_id == user_id,
            SupportCase.status.in_(("waiting_for_customer", "open", "in_progress")),
        )
        .order_by(SupportCase.updated_at.desc())
    ).all()
    for support_case in cases:
        waiting = support_case.status == "waiting_for_customer"
        ranked.append(
            (
                40 if waiting else 60,
                ActionItemValue(
                    id=f"case:{support_case.id}",
                    type="case",
                    priority="high" if waiting else "low",
                    title=(
                        f"Ärende {support_case.case_number} väntar på dig"
                        if waiting and language == "sv"
                        else f"Case {support_case.case_number} is waiting for you"
                        if waiting
                        else f"Ärende {support_case.case_number} är öppet"
                        if language == "sv"
                        else f"Case {support_case.case_number} is open"
                    ),
                    description=support_case.subject,
                    action_path=f"/cases/{support_case.id}",
                    due_at=_utc(support_case.updated_at),
                ),
            )
        )

    ranked.sort(
        key=lambda entry: (
            entry[0],
            -(entry[1].due_at.timestamp() if entry[1].due_at else 0),
            entry[1].id,
        )
    )
    items = [item for _rank, item in ranked[:8]]
    return ActionCenterValue(
        items=items,
        total=len(items),
        high_priority_count=sum(item.priority == "high" for item in items),
    )


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
