from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Literal, cast

from fastapi import APIRouter, Cookie, Depends, Header, Request, Response
from fastapi.responses import Response as BinaryResponse
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.adapters.sql import (
    SQLCaseAdapter,
    SQLCustomerAdapter,
    SQLDocumentAdapter,
    SQLNotificationAdapter,
    SQLProductAdapter,
)
from app.ai import SupportAIService
from app.audit import record_audit
from app.config import Settings
from app.database import get_db
from app.errors import APIError
from app.models import Document, Notice, Product, SupportCase, SupportCategory, User
from app.schemas import (
    AssistRequest,
    AssistResponse,
    AuthResponse,
    CaseCreateRequest,
    CaseListResponse,
    CaseMessageCreateRequest,
    CaseMessageResponse,
    CaseResponse,
    CaseStatus,
    CaseTimelineEvent,
    CategoryListResponse,
    CategoryResponse,
    DashboardResponse,
    DocumentListResponse,
    DocumentResponse,
    LoginRequest,
    NextAction,
    NoticeListResponse,
    NoticeReadUpdate,
    NoticeResponse,
    PreferenceResponse,
    PreferenceUpdate,
    ProductListResponse,
    ProductResponse,
    ProductType,
    RefreshRequest,
    UserResponse,
)
from app.security import (
    create_access_token,
    create_refresh_session,
    get_current_user,
    revoke_refresh_session,
    rotate_refresh_session,
    verify_pin,
)

router = APIRouter(prefix="/v1")
health_router = APIRouter(prefix="/health")


def _request_id(request: Request) -> str:
    return request.state.request_id


def _settings(request: Request) -> Settings:
    return request.app.state.settings


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def _utc_optional(value: datetime | None) -> datetime | None:
    return _utc(value) if value is not None else None


def _locale(request: Request, user: User | None = None) -> str:
    requested = request.headers.get("Accept-Language", "").lower()
    if requested.startswith("en"):
        return "en"
    if requested.startswith("sv"):
        return "sv"
    if user is not None and user.preferences is not None:
        return user.preferences.language
    return "sv"


def _user_response(user: User) -> UserResponse:
    preference = user.preferences
    return UserResponse(
        id=user.id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        personal_number_masked=user.personal_number_masked,
        phone_masked=user.phone_masked,
        preferences=PreferenceResponse(
            language=preference.language,
            email_notifications=preference.email_notifications,
            push_notifications=preference.push_notifications,
        ),
    )


def _product_response(product: Product) -> ProductResponse:
    return ProductResponse(
        id=product.id,
        type=cast(ProductType, product.type),
        title=product.title,
        account_number_masked=product.account_number_masked,
        balance_minor=product.balance_minor,
        currency=product.currency,
        interest_rate_bps=product.interest_rate_bps,
        status=product.status,
        available_credit_minor=product.available_credit_minor,
        credit_limit_minor=product.credit_limit_minor,
        next_payment_minor=product.next_payment_minor,
        next_payment_date=product.next_payment_date,
        description=product.description,
        details=product.details_json,
        related_document_ids=[document.id for document in product.documents],
    )


def _document_response(document: Document) -> DocumentResponse:
    return DocumentResponse(
        id=document.id,
        product_id=document.product_id,
        title=document.title,
        category=document.category,
        published_at=_utc(document.published_at),
        file_name=document.file_name,
        mime_type=document.mime_type,
        requires_acknowledgement=document.requires_acknowledgement,
        acknowledged_at=_utc_optional(document.acknowledged_at),
        viewed_at=_utc_optional(document.viewed_at),
    )


def _notice_response(notice: Notice) -> NoticeResponse:
    return NoticeResponse(
        id=notice.id,
        title=notice.title,
        body=notice.body,
        kind=cast(Literal["info", "important", "action_required"], notice.kind),
        published_at=_utc(notice.published_at),
        read_at=_utc_optional(notice.read_at),
        acknowledgement_required=notice.acknowledgement_required,
        acknowledged_at=_utc_optional(notice.acknowledged_at),
        action_path=notice.action_path,
    )


def _category_response(category: SupportCategory, locale: str) -> CategoryResponse:
    return CategoryResponse(
        id=category.id,
        label=category.label_en if locale == "en" else category.label_sv,
        description=category.description_en if locale == "en" else category.description_sv,
    )


def _case_response(case: SupportCase, locale: str) -> CaseResponse:
    category_label = case.category.label_en if locale == "en" else case.category.label_sv
    labels = {
        "sv": {
            "open": "Mottaget",
            "in_progress": "Under behandling",
            "waiting_for_customer": "Väntar på dig",
            "resolved": "Löst",
        },
        "en": {
            "open": "Received",
            "in_progress": "In progress",
            "waiting_for_customer": "Waiting for you",
            "resolved": "Resolved",
        },
    }[locale]
    ordered = ["open", "in_progress", "waiting_for_customer", "resolved"]
    current_index = ordered.index(case.status)
    timeline = [
        CaseTimelineEvent(
            status=cast(CaseStatus, status),
            label=labels[status],
            completed=index <= current_index,
            at=(
                _utc(case.created_at)
                if status == "open"
                else _utc(case.updated_at)
                if index == current_index
                else None
            ),
        )
        for index, status in enumerate(ordered)
    ]
    return CaseResponse(
        id=case.id,
        case_number=case.case_number,
        category_id=case.category_id,
        category_label=category_label,
        subject=case.subject,
        description=case.description,
        status=cast(CaseStatus, case.status),
        created_at=_utc(case.created_at),
        updated_at=_utc(case.updated_at),
        messages=[
            CaseMessageResponse(
                id=message.id,
                sender=cast(Literal["customer", "support"], message.sender),
                body=message.body,
                created_at=_utc(message.created_at),
            )
            for message in case.messages
        ],
        timeline=timeline,
    )


def _set_refresh_cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        key="tomorrow_refresh",
        value=token,
        max_age=settings.refresh_token_days * 24 * 60 * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/v1/auth",
    )


@router.post("/auth/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    email = payload.email.lower()
    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"{client_ip}:{email}"
    limiter = request.app.state.login_rate_limiter
    limiter.check(rate_key)
    user = db.scalar(select(User).where(func.lower(User.email) == email))
    if user is None or not user.is_active or not verify_pin(payload.pin, user.pin_hash):
        limiter.record_failure(rate_key)
        raise APIError(401, "invalid_credentials", "The email or PIN is incorrect.")
    limiter.reset(rate_key)

    settings = _settings(request)
    raw_refresh, refresh_session = create_refresh_session(
        db, user.id, settings, payload.device_name
    )
    access_token, expires_in = create_access_token(
        user.id, settings, session_id=refresh_session.id
    )
    record_audit(
        db,
        "auth.login",
        user_id=user.id,
        entity_type="refresh_session",
        entity_id=refresh_session.id,
        request_id=_request_id(request),
        data={"deviceName": payload.device_name},
    )
    db.commit()
    _set_refresh_cookie(response, raw_refresh, settings)
    is_web = request.headers.get("X-Client-Platform", "").lower() == "web"
    return AuthResponse(
        access_token=access_token,
        refresh_token=None if is_web else raw_refresh,
        expires_in=expires_in,
        user=_user_response(user),
    )


@router.post("/auth/refresh", response_model=AuthResponse)
def refresh(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    tomorrow_refresh: Annotated[str | None, Cookie()] = None,
    db: Session = Depends(get_db),
) -> AuthResponse:
    raw_token = payload.refresh_token if payload and payload.refresh_token else tomorrow_refresh
    if not raw_token:
        raise APIError(401, "refresh_token_required", "A refresh token is required.")
    settings = _settings(request)
    raw_new, session, user = rotate_refresh_session(db, raw_token, settings)
    access_token, expires_in = create_access_token(user.id, settings, session_id=session.id)
    record_audit(
        db,
        "auth.refresh",
        user_id=user.id,
        entity_type="refresh_session",
        entity_id=session.id,
        request_id=_request_id(request),
    )
    db.commit()
    _set_refresh_cookie(response, raw_new, settings)
    is_web = request.headers.get("X-Client-Platform", "").lower() == "web"
    return AuthResponse(
        access_token=access_token,
        refresh_token=None if is_web else raw_new,
        expires_in=expires_in,
        user=_user_response(user),
    )


@router.post("/auth/logout", status_code=204, response_class=Response, response_model=None)
def logout(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    tomorrow_refresh: Annotated[str | None, Cookie()] = None,
    db: Session = Depends(get_db),
) -> Response:
    raw_token = payload.refresh_token if payload and payload.refresh_token else tomorrow_refresh
    if raw_token:
        revoke_refresh_session(db, raw_token)
        record_audit(db, "auth.logout", request_id=_request_id(request))
        db.commit()
    settings = _settings(request)
    response.delete_cookie(
        "tomorrow_refresh",
        path="/v1/auth",
        secure=settings.cookie_secure,
        httponly=True,
        samesite=settings.cookie_samesite,
    )
    response.status_code = 204
    return response


@router.get("/me", response_model=UserResponse)
def get_me(user: User = Depends(get_current_user)) -> UserResponse:
    return _user_response(user)


@router.patch("/me/preferences", response_model=PreferenceResponse)
def update_preferences(
    payload: PreferenceUpdate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PreferenceResponse:
    preference = SQLCustomerAdapter(db).update_preferences(
        user,
        language=payload.language,
        email_notifications=payload.email_notifications,
        push_notifications=payload.push_notifications,
    )
    record_audit(
        db,
        "customer.preferences_updated",
        user_id=user.id,
        entity_type="customer",
        entity_id=user.id,
        request_id=_request_id(request),
    )
    db.commit()
    return PreferenceResponse.model_validate(preference)


@router.get("/products", response_model=ProductListResponse)
def list_products(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ProductListResponse:
    products = SQLProductAdapter(db).list_products(user.id)
    return ProductListResponse(items=[_product_response(product) for product in products])


@router.get("/products/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProductResponse:
    return _product_response(SQLProductAdapter(db).get_product(user.id, product_id))


@router.get("/documents", response_model=DocumentListResponse)
def list_documents(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> DocumentListResponse:
    documents = SQLDocumentAdapter(db).list_documents(user.id)
    return DocumentListResponse(
        items=[_document_response(document) for document in documents],
        pending_acknowledgements=sum(
            document.requires_acknowledgement and document.acknowledged_at is None
            for document in documents
        ),
    )


@router.get("/documents/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    document = SQLDocumentAdapter(db).get_document(user.id, document_id)
    return _document_response(document)


@router.get("/documents/{document_id}/file")
def get_document_file(
    document_id: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BinaryResponse:
    adapter = SQLDocumentAdapter(db)
    document = adapter.get_document(user.id, document_id)
    adapter.mark_viewed(document)
    record_audit(
        db,
        "document.viewed",
        user_id=user.id,
        entity_type="document",
        entity_id=document.id,
        request_id=_request_id(request),
    )
    db.commit()
    return BinaryResponse(
        content=document.content,
        media_type=document.mime_type,
        headers={
            "Content-Disposition": f'inline; filename="{document.file_name}"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/documents/{document_id}/acknowledge", response_model=DocumentResponse)
def acknowledge_document(
    document_id: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    adapter = SQLDocumentAdapter(db)
    document = adapter.acknowledge(adapter.get_document(user.id, document_id))
    record_audit(
        db,
        "document.acknowledged",
        user_id=user.id,
        entity_type="document",
        entity_id=document.id,
        request_id=_request_id(request),
    )
    db.commit()
    return _document_response(document)


@router.get("/notices", response_model=NoticeListResponse)
def list_notices(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> NoticeListResponse:
    notices = SQLNotificationAdapter(db).list_notices(user.id)
    return NoticeListResponse(
        items=[_notice_response(notice) for notice in notices],
        unread_count=sum(notice.read_at is None for notice in notices),
    )


@router.get("/notices/{notice_id}", response_model=NoticeResponse)
def get_notice(
    notice_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NoticeResponse:
    notice = SQLNotificationAdapter(db).get_notice(user.id, notice_id)
    return _notice_response(notice)


@router.patch("/notices/{notice_id}/read", response_model=NoticeResponse)
def set_notice_read(
    notice_id: str,
    payload: NoticeReadUpdate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NoticeResponse:
    adapter = SQLNotificationAdapter(db)
    notice = adapter.set_read(adapter.get_notice(user.id, notice_id), payload.read)
    record_audit(
        db,
        "notice.read_changed",
        user_id=user.id,
        entity_type="notice",
        entity_id=notice.id,
        request_id=_request_id(request),
        data={"read": payload.read},
    )
    db.commit()
    return _notice_response(notice)


@router.post("/notices/{notice_id}/acknowledge", response_model=NoticeResponse)
def acknowledge_notice(
    notice_id: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NoticeResponse:
    adapter = SQLNotificationAdapter(db)
    notice = adapter.acknowledge(adapter.get_notice(user.id, notice_id))
    record_audit(
        db,
        "notice.acknowledged",
        user_id=user.id,
        entity_type="notice",
        entity_id=notice.id,
        request_id=_request_id(request),
    )
    db.commit()
    return _notice_response(notice)


@router.get("/support/categories", response_model=CategoryListResponse)
def list_categories(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CategoryListResponse:
    categories = SQLCaseAdapter(db).list_categories()
    locale = _locale(request, user)
    return CategoryListResponse(
        items=[_category_response(category, locale) for category in categories]
    )


@router.post("/support/assist", response_model=AssistResponse)
def assist_support_request(
    payload: AssistRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssistResponse:
    categories = SQLCaseAdapter(db).list_categories()
    result = SupportAIService(_settings(request)).assist(payload.description, categories)
    record_audit(
        db,
        "support.ai_assist",
        user_id=user.id,
        entity_type="support_category",
        entity_id=result.category_id,
        request_id=_request_id(request),
        data={"mode": result.mode},
    )
    db.commit()
    return result


@router.get("/cases", response_model=CaseListResponse)
def list_cases(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CaseListResponse:
    cases = SQLCaseAdapter(db).list_cases(user.id)
    locale = _locale(request, user)
    return CaseListResponse(
        items=[_case_response(case, locale) for case in cases],
        open_count=sum(case.status != "resolved" for case in cases),
    )


@router.post("/cases", response_model=CaseResponse, status_code=201)
def create_case(
    payload: CaseCreateRequest,
    request: Request,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CaseResponse:
    if idempotency_key and len(idempotency_key) > 120:
        raise APIError(422, "invalid_idempotency_key", "The idempotency key is too long.")
    adapter = SQLCaseAdapter(db)
    case = adapter.create_case(
        user.id,
        payload.category_id,
        payload.subject,
        payload.description,
        idempotency_key,
    )
    record_audit(
        db,
        "case.created",
        user_id=user.id,
        entity_type="case",
        entity_id=case.id,
        request_id=_request_id(request),
    )
    db.commit()
    case = adapter.get_case(user.id, case.id)
    return _case_response(case, _locale(request, user))


@router.get("/cases/{case_id}", response_model=CaseResponse)
def get_case(
    case_id: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CaseResponse:
    case = SQLCaseAdapter(db).get_case(user.id, case_id)
    return _case_response(case, _locale(request, user))


@router.post("/cases/{case_id}/messages", response_model=CaseResponse, status_code=201)
def add_case_message(
    case_id: str,
    payload: CaseMessageCreateRequest,
    request: Request,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CaseResponse:
    if idempotency_key and len(idempotency_key) > 120:
        raise APIError(422, "invalid_idempotency_key", "The idempotency key is too long.")
    adapter = SQLCaseAdapter(db)
    case = adapter.get_case(user.id, case_id)
    message = adapter.add_message(case, payload.body, idempotency_key)
    record_audit(
        db,
        "case.message_added",
        user_id=user.id,
        entity_type="case_message",
        entity_id=message.id,
        request_id=_request_id(request),
    )
    db.commit()
    case = adapter.get_case(user.id, case_id)
    return _case_response(case, _locale(request, user))


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardResponse:
    products = SQLProductAdapter(db).list_products(user.id)
    documents = SQLDocumentAdapter(db).list_documents(user.id)
    notices = SQLNotificationAdapter(db).list_notices(user.id)
    cases = SQLCaseAdapter(db).list_cases(user.id)
    locale = _locale(request, user)
    pending_documents = [
        document
        for document in documents
        if document.requires_acknowledgement and document.acknowledged_at is None
    ]
    action_notices = [
        notice
        for notice in notices
        if notice.acknowledgement_required and notice.acknowledged_at is None
    ]
    next_actions: list[NextAction] = []
    if pending_documents:
        document = pending_documents[0]
        next_actions.append(
            NextAction(
                id=f"document-{document.id}",
                title="Review terms" if locale == "en" else "Läs nya villkor",
                description=document.title,
                kind="document",
                path=f"/documents/{document.id}",
            )
        )
    if action_notices:
        notice = action_notices[0]
        next_actions.append(
            NextAction(
                id=f"notice-{notice.id}",
                title="Important notice" if locale == "en" else "Viktigt meddelande",
                description=notice.title,
                kind="notice",
                path=notice.action_path or "/inbox",
            )
        )
    waiting_cases = [case for case in cases if case.status == "waiting_for_customer"]
    if waiting_cases:
        case = waiting_cases[0]
        next_actions.append(
            NextAction(
                id=f"case-{case.id}",
                title="Reply to support" if locale == "en" else "Svara kundservice",
                description=case.subject,
                kind="case",
                path=f"/cases/{case.id}",
            )
        )
    return DashboardResponse(
        greeting=(f"Hello, {user.first_name}" if locale == "en" else f"Hej, {user.first_name}"),
        total_assets_minor=sum(
            product.balance_minor for product in products if product.type == "savings"
        ),
        total_debt_minor=sum(
            product.balance_minor for product in products if product.type in {"mortgage", "credit"}
        ),
        currency="SEK",
        products=[_product_response(product) for product in products],
        unread_notices=sum(notice.read_at is None for notice in notices),
        pending_documents=len(pending_documents),
        open_cases=sum(case.status != "resolved" for case in cases),
        next_actions=next_actions,
    )


@health_router.get("/live")
def live() -> dict[str, str]:
    return {"status": "ok"}


@health_router.get("/ready")
def ready(db: Session = Depends(get_db)) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise APIError(503, "database_unavailable", "The database is not ready.") from exc
    return {"status": "ready"}
