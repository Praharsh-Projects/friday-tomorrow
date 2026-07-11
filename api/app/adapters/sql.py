from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.errors import APIError
from app.models import (
    CaseMessage,
    Document,
    Notice,
    Preference,
    Product,
    SupportCase,
    SupportCategory,
    User,
)


class SQLCustomerAdapter:
    def __init__(self, db: Session) -> None:
        self.db = db

    def update_preferences(
        self,
        user: User,
        *,
        language: str | None,
        email_notifications: bool | None,
        push_notifications: bool | None,
    ) -> Preference:
        preference = user.preferences
        if preference is None:
            preference = Preference(user_id=user.id)
            self.db.add(preference)
        if language is not None:
            preference.language = language
        if email_notifications is not None:
            preference.email_notifications = email_notifications
        if push_notifications is not None:
            preference.push_notifications = push_notifications
        preference.updated_at = datetime.now(UTC)
        self.db.flush()
        return preference


class SQLProductAdapter:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_products(self, user_id: str) -> list[Product]:
        return list(
            self.db.scalars(
                select(Product)
                .options(selectinload(Product.documents))
                .where(Product.user_id == user_id)
                .order_by(Product.created_at, Product.id)
            ).all()
        )

    def get_product(self, user_id: str, product_id: str) -> Product:
        product = self.db.scalar(
            select(Product)
            .options(selectinload(Product.documents))
            .where(Product.id == product_id, Product.user_id == user_id)
        )
        if product is None:
            raise APIError(404, "product_not_found", "The product could not be found.")
        return product


class SQLDocumentAdapter:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_documents(self, user_id: str) -> list[Document]:
        return list(
            self.db.scalars(
                select(Document)
                .where(Document.user_id == user_id)
                .order_by(Document.published_at.desc())
            ).all()
        )

    def get_document(self, user_id: str, document_id: str) -> Document:
        document = self.db.scalar(
            select(Document).where(Document.id == document_id, Document.user_id == user_id)
        )
        if document is None:
            raise APIError(404, "document_not_found", "The document could not be found.")
        return document

    def mark_viewed(self, document: Document) -> Document:
        if document.viewed_at is None:
            document.viewed_at = datetime.now(UTC)
            self.db.flush()
        return document

    def acknowledge(self, document: Document) -> Document:
        if not document.requires_acknowledgement:
            raise APIError(
                409,
                "acknowledgement_not_required",
                "This document does not require acknowledgement.",
            )
        if document.acknowledged_at is None:
            document.acknowledged_at = datetime.now(UTC)
            self.db.flush()
        return document


class SQLNotificationAdapter:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_notices(self, user_id: str) -> list[Notice]:
        return list(
            self.db.scalars(
                select(Notice)
                .where(Notice.user_id == user_id)
                .order_by(Notice.published_at.desc())
            ).all()
        )

    def get_notice(self, user_id: str, notice_id: str) -> Notice:
        notice = self.db.scalar(
            select(Notice).where(Notice.id == notice_id, Notice.user_id == user_id)
        )
        if notice is None:
            raise APIError(404, "notice_not_found", "The notice could not be found.")
        return notice

    def set_read(self, notice: Notice, read: bool) -> Notice:
        notice.read_at = datetime.now(UTC) if read else None
        self.db.flush()
        return notice

    def acknowledge(self, notice: Notice) -> Notice:
        if not notice.acknowledgement_required:
            raise APIError(
                409,
                "acknowledgement_not_required",
                "This notice does not require acknowledgement.",
            )
        now = datetime.now(UTC)
        if notice.acknowledged_at is None:
            notice.acknowledged_at = now
        if notice.read_at is None:
            notice.read_at = now
        self.db.flush()
        return notice


class SQLCaseAdapter:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_categories(self) -> list[SupportCategory]:
        return list(
            self.db.scalars(
                select(SupportCategory).order_by(
                    SupportCategory.sort_order, SupportCategory.label_sv
                )
            ).all()
        )

    def list_cases(self, user_id: str) -> list[SupportCase]:
        return list(
            self.db.scalars(
                select(SupportCase)
                .options(
                    selectinload(SupportCase.category), selectinload(SupportCase.messages)
                )
                .where(SupportCase.user_id == user_id)
                .order_by(SupportCase.updated_at.desc())
            ).all()
        )

    def get_case(self, user_id: str, case_id: str) -> SupportCase:
        case = self.db.scalar(
            select(SupportCase)
            .options(selectinload(SupportCase.category), selectinload(SupportCase.messages))
            .where(SupportCase.id == case_id, SupportCase.user_id == user_id)
        )
        if case is None:
            raise APIError(404, "case_not_found", "The support case could not be found.")
        return case

    def create_case(
        self,
        user_id: str,
        category_id: str,
        subject: str,
        description: str,
        idempotency_key: str | None,
    ) -> SupportCase:
        if idempotency_key:
            existing = self.db.scalar(
                select(SupportCase)
                .options(
                    selectinload(SupportCase.category), selectinload(SupportCase.messages)
                )
                .where(
                    SupportCase.user_id == user_id,
                    SupportCase.idempotency_key == idempotency_key,
                )
            )
            if existing is not None:
                return existing

        category = self.db.get(SupportCategory, category_id)
        if category is None:
            raise APIError(422, "invalid_category", "Select a valid support category.")

        count = self.db.scalar(select(func.count()).select_from(SupportCase)) or 0
        now = datetime.now(UTC)
        case = SupportCase(
            id=str(uuid4()),
            case_number=f"TMR-{now.year}-{count + 1:04d}",
            user_id=user_id,
            category_id=category_id,
            subject=subject.strip(),
            description=description.strip(),
            status="open",
            idempotency_key=idempotency_key,
            created_at=now,
            updated_at=now,
            category=category,
        )
        self.db.add(case)
        self.db.flush()
        return case

    def add_message(
        self, case: SupportCase, body: str, idempotency_key: str | None
    ) -> CaseMessage:
        if case.status == "resolved":
            raise APIError(409, "case_resolved", "A resolved case cannot receive new messages.")
        if idempotency_key:
            existing = self.db.scalar(
                select(CaseMessage).where(
                    CaseMessage.case_id == case.id,
                    CaseMessage.idempotency_key == idempotency_key,
                )
            )
            if existing is not None:
                return existing
        message = CaseMessage(
            id=str(uuid4()),
            case=case,
            sender="customer",
            body=body.strip(),
            idempotency_key=idempotency_key,
        )
        case.updated_at = datetime.now(UTC)
        self.db.add(message)
        self.db.flush()
        return message
