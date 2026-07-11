from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Literal, cast

from fastapi import APIRouter, Depends, Header, Request, Response
from fastapi.responses import Response as BinaryResponse
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit import record_audit
from app.database import get_db
from app.errors import APIError
from app.models import AuditEvent, Product, RefreshSession, Transaction, TransactionQuote, User
from app.outbox import enqueue_outbox
from app.schemas import (
    LedgerEntryResponse,
    ProductSimulationRequest,
    ProductSimulationResponse,
    ProductType,
    SecurityEventListResponse,
    SecurityEventResponse,
    SecuritySessionListResponse,
    SecuritySessionResponse,
    SimulationDifference,
    SimulationProjection,
    StepUpPurpose,
    StepUpRequest,
    StepUpResponse,
    TransactionCreateRequest,
    TransactionKind,
    TransactionListResponse,
    TransactionQuoteCreateRequest,
    TransactionQuoteResponse,
    TransactionResponse,
    TransactionStatus,
)
from app.security import (
    consume_step_up_grant,
    create_step_up_grant,
    get_current_user,
    verify_pin,
)
from app.transaction_service import (
    as_utc,
    cancel_transaction,
    create_quote,
    create_transaction,
    find_idempotent_transaction,
    get_owned_quote,
    get_transaction,
    list_transactions,
    owned_product,
)

advanced_router = APIRouter(prefix="/v1")


def _optional_utc(value: datetime | None) -> datetime | None:
    return as_utc(value) if value is not None else None


def _request_id(request: Request) -> str:
    return request.state.request_id


def _current_session(
    request: Request, db: Session, user: User, *, require_active: bool = True
) -> RefreshSession:
    session_id = getattr(request.state, "auth_session_id", None)
    if not isinstance(session_id, str):
        raise APIError(401, "session_context_required", "Please sign in again to continue.")
    session = db.scalar(
        select(RefreshSession).where(
            RefreshSession.id == session_id, RefreshSession.user_id == user.id
        )
    )
    if session is None or (require_active and session.revoked_at is not None):
        raise APIError(401, "session_unavailable", "The current session is no longer active.")
    return session


def _quote_response(quote: TransactionQuote) -> TransactionQuoteResponse:
    disclosures = (
        [
            "The credit balance updates immediately after confirmation.",
            "This action cannot be cancelled after completion.",
        ]
        if quote.kind == "ownProductTransfer"
        else [
            "The extra payment is scheduled for the next banking day.",
            "You can cancel it while the status is pending.",
        ]
    )
    return TransactionQuoteResponse(
        id=quote.id,
        kind=cast(TransactionKind, quote.kind),
        source_product_id=quote.source_product_id,
        target_product_id=quote.target_product_id,
        amount_minor=quote.amount_minor,
        fee_minor=quote.fee_minor,
        total_debit_minor=quote.total_debit_minor,
        currency=quote.currency,
        execution=cast(Literal["immediate", "pending"], quote.execution),
        requires_step_up=True,
        scheduled_for=_optional_utc(quote.scheduled_for),
        expires_at=as_utc(quote.expires_at),
        disclosures=disclosures,
    )


def _transaction_response(transaction: Transaction) -> TransactionResponse:
    return TransactionResponse(
        id=transaction.id,
        reference=transaction.reference,
        quote_id=transaction.quote_id,
        kind=cast(TransactionKind, transaction.kind),
        source_product_id=transaction.source_product_id,
        target_product_id=transaction.target_product_id,
        amount_minor=transaction.amount_minor,
        fee_minor=transaction.fee_minor,
        currency=transaction.currency,
        status=cast(TransactionStatus, transaction.status),
        cancellable=(
            transaction.kind == "mortgageExtraPayment" and transaction.status == "pending"
        ),
        scheduled_for=_optional_utc(transaction.scheduled_for),
        created_at=as_utc(transaction.created_at),
        completed_at=_optional_utc(transaction.completed_at),
        cancelled_at=_optional_utc(transaction.cancelled_at),
        failure_reason=transaction.failure_reason,
        ledger_entries=[
            LedgerEntryResponse(
                id=entry.id,
                product_id=entry.product_id,
                account_code=entry.account_code,
                direction=cast(Literal["debit", "credit"], entry.direction),
                amount_minor=entry.amount_minor,
                balance_after_minor=entry.balance_after_minor,
                created_at=as_utc(entry.created_at),
            )
            for entry in transaction.ledger_entries
        ],
    )


@advanced_router.post("/auth/step-up", response_model=StepUpResponse)
def step_up(
    payload: StepUpRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StepUpResponse:
    session = _current_session(request, db, user)
    rate_key = f"step-up:{session.id}"
    limiter = request.app.state.login_rate_limiter
    limiter.check(rate_key)
    if not verify_pin(payload.pin, user.pin_hash):
        limiter.record_failure(rate_key)
        raise APIError(401, "invalid_credentials", "The PIN is incorrect.")
    limiter.reset(rate_key)

    if payload.purpose == "transaction":
        quote = get_owned_quote(db, user.id, payload.resource_id)
        if quote.status != "active":
            raise APIError(409, "quote_unavailable", "This transaction quote is not active.")
        if as_utc(quote.expires_at) <= datetime.now(UTC):
            raise APIError(409, "quote_expired", "This transaction quote has expired.")
    else:
        target = db.scalar(
            select(RefreshSession).where(
                RefreshSession.id == payload.resource_id,
                RefreshSession.user_id == user.id,
            )
        )
        if target is None:
            raise APIError(404, "session_not_found", "The session could not be found.")
        if target.revoked_at is not None:
            raise APIError(409, "session_already_revoked", "The session is already revoked.")

    raw_token, grant = create_step_up_grant(
        db,
        user_id=user.id,
        session_id=session.id,
        purpose=payload.purpose,
        resource_id=payload.resource_id,
    )
    record_audit(
        db,
        "security.step_up_created",
        user_id=user.id,
        entity_type="step_up_grant",
        entity_id=grant.id,
        request_id=_request_id(request),
        data={"purpose": payload.purpose, "resourceId": payload.resource_id},
    )
    db.commit()
    return StepUpResponse(
        step_up_token=raw_token,
        purpose=cast(StepUpPurpose, grant.purpose),
        resource_id=grant.resource_id,
        expires_at=as_utc(grant.expires_at),
        expires_in=300,
    )


@advanced_router.get("/security/sessions", response_model=SecuritySessionListResponse)
def security_sessions(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SecuritySessionListResponse:
    current = _current_session(request, db, user, require_active=False)
    sessions = list(
        db.scalars(
            select(RefreshSession)
            .where(RefreshSession.user_id == user.id)
            .order_by(RefreshSession.created_at.desc())
        ).all()
    )
    return SecuritySessionListResponse(
        items=[
            SecuritySessionResponse(
                id=session.id,
                device_name=session.device_name,
                created_at=as_utc(session.created_at),
                last_used_at=_optional_utc(session.last_used_at),
                expires_at=as_utc(session.expires_at),
                current=session.id == current.id,
                revoked=session.revoked_at is not None,
            )
            for session in sessions
        ]
    )


@advanced_router.delete(
    "/security/sessions/{session_id}",
    status_code=204,
    response_class=Response,
    response_model=None,
)
def revoke_security_session(
    session_id: str,
    request: Request,
    response: Response,
    step_up_token: Annotated[str | None, Header(alias="X-Step-Up-Token")] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    current = _current_session(request, db, user)
    target = db.scalar(
        select(RefreshSession).where(
            RefreshSession.id == session_id, RefreshSession.user_id == user.id
        )
    )
    if target is None:
        raise APIError(404, "session_not_found", "The session could not be found.")
    if target.revoked_at is not None:
        raise APIError(409, "session_already_revoked", "The session is already revoked.")
    consume_step_up_grant(
        db,
        raw_token=step_up_token,
        user_id=user.id,
        session_id=current.id,
        purpose="sessionRevocation",
        resource_id=target.id,
    )
    target.revoked_at = datetime.now(UTC)
    record_audit(
        db,
        "security.session_revoked",
        user_id=user.id,
        entity_type="refresh_session",
        entity_id=target.id,
        request_id=_request_id(request),
        data={"current": target.id == current.id},
    )
    enqueue_outbox(
        db,
        user_id=user.id,
        event_type="security.session_revoked",
        entity_type="refresh_session",
        entity_id=target.id,
        payload={"current": target.id == current.id},
    )
    db.commit()
    response.status_code = 204
    return response


@advanced_router.get("/security/events", response_model=SecurityEventListResponse)
def security_events(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> SecurityEventListResponse:
    events = list(
        db.scalars(
            select(AuditEvent)
            .where(
                AuditEvent.user_id == user.id,
                or_(
                    AuditEvent.event_type.like("auth.%"),
                    AuditEvent.event_type.like("security.%"),
                    AuditEvent.event_type.like("transaction.%"),
                ),
            )
            .order_by(AuditEvent.created_at.desc())
            .limit(50)
        ).all()
    )
    titles = {
        "auth.login": "Signed in",
        "auth.refresh": "Session refreshed",
        "auth.logout": "Signed out",
        "security.step_up_created": "Identity confirmed",
        "security.session_revoked": "Session revoked",
        "transaction.quoted": "Transaction reviewed",
        "transaction.created": "Transaction confirmed",
        "transaction.cancelled": "Transaction cancelled",
    }
    return SecurityEventListResponse(
        items=[
            SecurityEventResponse(
                id=event.id,
                event_type=event.event_type,
                title=titles.get(event.event_type, "Security activity"),
                description=_security_event_description(event),
                created_at=as_utc(event.created_at),
            )
            for event in events
        ]
    )


def _security_event_description(event: AuditEvent) -> str:
    if event.event_type == "security.session_revoked":
        return "A signed-in device was removed from the account."
    if event.event_type.startswith("transaction."):
        return "A protected transaction action was recorded."
    if event.event_type == "security.step_up_created":
        return "A PIN check approved one protected action."
    return "Account access activity was recorded."


@advanced_router.post("/transactions/quotes", response_model=TransactionQuoteResponse)
def quote_transaction(
    payload: TransactionQuoteCreateRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionQuoteResponse:
    quote = create_quote(
        db,
        user_id=user.id,
        kind=payload.kind,
        source_product_id=payload.source_product_id,
        target_product_id=payload.target_product_id,
        amount_minor=payload.amount_minor,
    )
    record_audit(
        db,
        "transaction.quoted",
        user_id=user.id,
        entity_type="transaction_quote",
        entity_id=quote.id,
        request_id=_request_id(request),
        data={"kind": payload.kind},
    )
    enqueue_outbox(
        db,
        user_id=user.id,
        event_type="transaction.quoted",
        entity_type="transaction_quote",
        entity_id=quote.id,
        payload={"kind": quote.kind, "execution": quote.execution},
    )
    db.commit()
    return _quote_response(quote)


@advanced_router.get("/transactions", response_model=TransactionListResponse)
def transactions(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> TransactionListResponse:
    return TransactionListResponse(
        items=[_transaction_response(item) for item in list_transactions(db, user.id)]
    )


@advanced_router.post("/transactions", response_model=TransactionResponse, status_code=201)
def confirm_transaction(
    payload: TransactionCreateRequest,
    request: Request,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    step_up_token: Annotated[str | None, Header(alias="X-Step-Up-Token")] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionResponse:
    if not idempotency_key:
        raise APIError(422, "idempotency_key_required", "An Idempotency-Key header is required.")
    if len(idempotency_key) > 120:
        raise APIError(422, "invalid_idempotency_key", "The idempotency key is too long.")
    existing = find_idempotent_transaction(db, user.id, idempotency_key)
    if existing is not None:
        if existing.quote_id != payload.quote_id:
            raise APIError(
                409,
                "idempotency_conflict",
                "This idempotency key was used for a different transaction.",
            )
        return _transaction_response(existing)

    current = _current_session(request, db, user)
    quote = get_owned_quote(db, user.id, payload.quote_id)
    consume_step_up_grant(
        db,
        raw_token=step_up_token,
        user_id=user.id,
        session_id=current.id,
        purpose="transaction",
        resource_id=quote.id,
    )
    transaction = create_transaction(
        db, user=user, quote=quote, idempotency_key=idempotency_key
    )
    record_audit(
        db,
        "transaction.created",
        user_id=user.id,
        entity_type="transaction",
        entity_id=transaction.id,
        request_id=_request_id(request),
        data={"kind": transaction.kind, "status": transaction.status},
    )
    enqueue_outbox(
        db,
        user_id=user.id,
        event_type="transaction.created",
        entity_type="transaction",
        entity_id=transaction.id,
        payload={"kind": transaction.kind, "status": transaction.status},
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        existing = find_idempotent_transaction(db, user.id, idempotency_key)
        if existing is not None and existing.quote_id == payload.quote_id:
            return _transaction_response(existing)
        raise APIError(
            409, "transaction_conflict", "The transaction could not be confirmed twice."
        ) from exc
    transaction = get_transaction(db, user.id, transaction.id)
    return _transaction_response(transaction)


@advanced_router.get("/transactions/{transaction_id}", response_model=TransactionResponse)
def transaction_detail(
    transaction_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionResponse:
    return _transaction_response(get_transaction(db, user.id, transaction_id))


@advanced_router.post(
    "/transactions/{transaction_id}/cancel", response_model=TransactionResponse
)
def cancel_pending_transaction(
    transaction_id: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionResponse:
    transaction = cancel_transaction(get_transaction(db, user.id, transaction_id))
    record_audit(
        db,
        "transaction.cancelled",
        user_id=user.id,
        entity_type="transaction",
        entity_id=transaction.id,
        request_id=_request_id(request),
    )
    enqueue_outbox(
        db,
        user_id=user.id,
        event_type="transaction.cancelled",
        entity_type="transaction",
        entity_id=transaction.id,
    )
    db.commit()
    return _transaction_response(transaction)


@advanced_router.get("/transactions/{transaction_id}/receipt")
def transaction_receipt(
    transaction_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BinaryResponse:
    transaction = get_transaction(db, user.id, transaction_id)
    if transaction.receipt is None:
        raise APIError(409, "receipt_not_ready", "A receipt is not available yet.")
    return BinaryResponse(
        content=transaction.receipt.content,
        media_type=transaction.receipt.mime_type,
        headers={
            "Content-Disposition": f'inline; filename="{transaction.receipt.file_name}"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@advanced_router.post(
    "/products/{product_id}/simulations", response_model=ProductSimulationResponse
)
def simulate_product(
    product_id: str,
    payload: ProductSimulationRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProductSimulationResponse:
    product = owned_product(db, user.id, product_id)
    allowed = {
        "mortgage": {"mortgageRateChange", "mortgageExtraPayment"},
        "credit": {"creditRepayment"},
        "savings": {"savingsGoal"},
    }
    if payload.kind not in allowed.get(product.type, set()):
        raise APIError(
            422,
            "simulation_not_supported",
            "This simulation is not available for the selected product.",
        )
    return _run_simulation(product, payload)


def _run_simulation(
    product: Product, payload: ProductSimulationRequest
) -> ProductSimulationResponse:
    horizon = payload.horizon_months
    monthly_rate = product.interest_rate_bps / 10_000 / 12
    inputs = {"horizonMonths": horizon}
    if payload.amount_minor is not None:
        inputs["amountMinor"] = payload.amount_minor
    if payload.rate_change_bps is not None:
        inputs["rateChangeBps"] = payload.rate_change_bps
    if payload.target_amount_minor is not None:
        inputs["targetAmountMinor"] = payload.target_amount_minor

    if payload.kind in {"mortgageRateChange", "mortgageExtraPayment"}:
        amortization = int(product.details_json.get("amortizationMinor", 0))
        baseline_end = max(0, product.balance_minor - amortization * horizon)
        baseline_interest = round(
            ((product.balance_minor + baseline_end) / 2) * monthly_rate * horizon
        )
        if payload.kind == "mortgageRateChange":
            projected_rate = (
                product.interest_rate_bps + (payload.rate_change_bps or 0)
            ) / 10_000 / 12
            projected_end = baseline_end
            projected_interest = round(
                ((product.balance_minor + projected_end) / 2) * projected_rate * horizon
            )
            months_saved = None
        else:
            amount = min(payload.amount_minor or 0, product.balance_minor)
            projected_start = product.balance_minor - amount
            projected_end = max(0, projected_start - amortization * horizon)
            projected_interest = round(
                ((projected_start + projected_end) / 2) * monthly_rate * horizon
            )
            months_saved = amount // amortization if amortization else None
        baseline_monthly = amortization + round(product.balance_minor * monthly_rate)
        projected_monthly = amortization + round(
            (product.balance_minor - (payload.amount_minor or 0))
            * (
                (product.interest_rate_bps + (payload.rate_change_bps or 0))
                / 10_000
                / 12
            )
        )
        assumptions = [
            "The interest rate and amortization remain unchanged during the horizon.",
            "This is an estimate, not a binding offer.",
        ]
    elif payload.kind == "creditRepayment":
        baseline_payment = product.next_payment_minor or max(1, product.balance_minor // 20)
        projected_payment = payload.amount_minor or baseline_payment
        baseline_end, baseline_interest = _repayment_projection(
            product.balance_minor, monthly_rate, baseline_payment, horizon
        )
        projected_end, projected_interest = _repayment_projection(
            product.balance_minor, monthly_rate, projected_payment, horizon
        )
        baseline_monthly = baseline_payment
        projected_monthly = projected_payment
        months_saved = max(
            0,
            _months_to_repay(product.balance_minor, monthly_rate, baseline_payment)
            - _months_to_repay(product.balance_minor, monthly_rate, projected_payment),
        )
        assumptions = [
            "No new credit purchases are included.",
            "The current interest rate is assumed to remain unchanged.",
        ]
    else:
        contribution = payload.amount_minor or 50_000
        baseline_end, baseline_interest = _savings_projection(
            product.balance_minor, monthly_rate, 0, horizon
        )
        projected_end, projected_interest = _savings_projection(
            product.balance_minor, monthly_rate, contribution, horizon
        )
        baseline_monthly = 0
        projected_monthly = contribution
        target = payload.target_amount_minor or projected_end
        months_saved = max(
            0,
            _months_to_goal(product.balance_minor, monthly_rate, target, 0)
            - _months_to_goal(product.balance_minor, monthly_rate, target, contribution),
        )
        assumptions = [
            "The monthly contribution is made at the end of each month.",
            "The current savings rate is assumed to remain unchanged.",
        ]

    return ProductSimulationResponse(
        product_id=product.id,
        product_type=cast(ProductType, product.type),
        kind=payload.kind,
        horizon_months=horizon,
        inputs=inputs,
        baseline=SimulationProjection(
            balance_minor=baseline_end,
            total_interest_minor=baseline_interest,
            monthly_payment_minor=baseline_monthly,
        ),
        projected=SimulationProjection(
            balance_minor=projected_end,
            total_interest_minor=projected_interest,
            monthly_payment_minor=projected_monthly,
        ),
        difference=SimulationDifference(
            balance_minor=projected_end - baseline_end,
            interest_saved_minor=baseline_interest - projected_interest,
            months_saved=months_saved,
        ),
        assumptions=assumptions,
    )


def _repayment_projection(
    balance: int, monthly_rate: float, payment: int, months: int
) -> tuple[int, int]:
    total_interest = 0
    current = balance
    for _ in range(months):
        interest = round(current * monthly_rate)
        total_interest += interest
        current = max(0, current + interest - payment)
    return current, total_interest


def _months_to_repay(balance: int, monthly_rate: float, payment: int) -> int:
    current = balance
    for month in range(1, 361):
        current = max(0, current + round(current * monthly_rate) - payment)
        if current == 0:
            return month
    return 360


def _savings_projection(
    balance: int, monthly_rate: float, contribution: int, months: int
) -> tuple[int, int]:
    total_interest = 0
    current = balance
    for _ in range(months):
        interest = round(current * monthly_rate)
        total_interest += interest
        current += interest + contribution
    return current, total_interest


def _months_to_goal(
    balance: int, monthly_rate: float, target: int, contribution: int
) -> int:
    current = balance
    if current >= target:
        return 0
    for month in range(1, 361):
        current += round(current * monthly_rate) + contribution
        if current >= target:
            return month
    return 360
