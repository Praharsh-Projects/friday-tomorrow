from __future__ import annotations

from typing import Protocol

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


class CustomerAdapter(Protocol):
    def update_preferences(
        self,
        user: User,
        *,
        language: str | None,
        email_notifications: bool | None,
        push_notifications: bool | None,
    ) -> Preference: ...


class ProductAdapter(Protocol):
    def list_products(self, user_id: str) -> list[Product]: ...

    def get_product(self, user_id: str, product_id: str) -> Product: ...


class DocumentAdapter(Protocol):
    def list_documents(self, user_id: str) -> list[Document]: ...

    def get_document(self, user_id: str, document_id: str) -> Document: ...

    def mark_viewed(self, document: Document) -> Document: ...

    def acknowledge(self, document: Document) -> Document: ...


class NotificationAdapter(Protocol):
    def list_notices(self, user_id: str) -> list[Notice]: ...

    def get_notice(self, user_id: str, notice_id: str) -> Notice: ...

    def set_read(self, notice: Notice, read: bool) -> Notice: ...

    def acknowledge(self, notice: Notice) -> Notice: ...


class CaseAdapter(Protocol):
    def list_categories(self) -> list[SupportCategory]: ...

    def list_cases(self, user_id: str) -> list[SupportCase]: ...

    def get_case(self, user_id: str, case_id: str) -> SupportCase: ...

    def create_case(
        self,
        user_id: str,
        category_id: str,
        subject: str,
        description: str,
        idempotency_key: str | None,
    ) -> SupportCase: ...

    def add_message(
        self, case: SupportCase, body: str, idempotency_key: str | None
    ) -> CaseMessage: ...

