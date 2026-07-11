from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.errors import APIError
from app.models import LedgerEntry, Product, Receipt, Transaction, TransactionQuote, User
from app.pdf_fixture import build_transaction_receipt_pdf

# A deliberately conservative demo guardrail. It is enforced on confirmation
# as well as quote creation so parallel quotes cannot bypass it.
DAILY_TRANSACTION_LIMIT_MINOR = 5_000_000


def as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def next_banking_day(value: datetime) -> datetime:
    day = value.date() + timedelta(days=1)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return datetime.combine(day, time(hour=9), tzinfo=UTC)


def owned_product(db: Session, user_id: str, product_id: str) -> Product:
    product = db.scalar(
        select(Product).where(Product.id == product_id, Product.user_id == user_id)
    )
    if product is None:
        raise APIError(404, "product_not_found", "The product could not be found.")
    return product


def create_quote(
    db: Session,
    *,
    user_id: str,
    kind: str,
    source_product_id: str,
    target_product_id: str,
    amount_minor: int,
) -> TransactionQuote:
    if source_product_id == target_product_id:
        raise APIError(422, "invalid_product_pair", "Choose two different products.")
    source = owned_product(db, user_id, source_product_id)
    target = owned_product(db, user_id, target_product_id)
    expected_target = "credit" if kind == "ownProductTransfer" else "mortgage"
    if source.type != "savings" or target.type != expected_target:
        raise APIError(
            422,
            "invalid_product_pair",
            "The selected products are not valid for this transaction type.",
        )
    minimum = 10_000 if kind == "ownProductTransfer" else 100_000
    if amount_minor < minimum:
        raise APIError(
            422,
            "amount_too_small",
            f"The minimum amount is {minimum} minor units.",
        )
    reserved = db.scalar(
        select(func.coalesce(func.sum(Transaction.amount_minor + Transaction.fee_minor), 0)).where(
            Transaction.user_id == user_id,
            Transaction.source_product_id == source.id,
            Transaction.status == "pending",
        )
    )
    available = source.balance_minor - int(reserved or 0)
    if amount_minor > available:
        raise APIError(422, "insufficient_funds", "The savings balance is not sufficient.")
    if amount_minor > target.balance_minor:
        raise APIError(
            422,
            "amount_exceeds_debt",
            "The amount cannot be greater than the outstanding balance.",
        )

    now = datetime.now(UTC)
    _ensure_daily_limit(db, user_id=user_id, amount_minor=amount_minor, now=now)
    quote = TransactionQuote(
        id=str(uuid4()),
        user_id=user_id,
        kind=kind,
        source_product_id=source.id,
        target_product_id=target.id,
        amount_minor=amount_minor,
        fee_minor=0,
        total_debit_minor=amount_minor,
        currency="SEK",
        execution="immediate" if kind == "ownProductTransfer" else "pending",
        scheduled_for=next_banking_day(now) if kind == "mortgageExtraPayment" else None,
        status="active",
        expires_at=now + timedelta(minutes=5),
    )
    db.add(quote)
    db.flush()
    return quote


def get_owned_quote(db: Session, user_id: str, quote_id: str) -> TransactionQuote:
    quote = db.scalar(
        select(TransactionQuote).where(
            TransactionQuote.id == quote_id, TransactionQuote.user_id == user_id
        )
    )
    if quote is None:
        raise APIError(404, "quote_not_found", "The transaction quote could not be found.")
    return quote


def list_transactions(db: Session, user_id: str) -> list[Transaction]:
    return list(
        db.scalars(
            select(Transaction)
            .options(
                selectinload(Transaction.ledger_entries), selectinload(Transaction.receipt)
            )
            .where(Transaction.user_id == user_id)
            .order_by(Transaction.created_at.desc())
        ).all()
    )


def get_transaction(db: Session, user_id: str, transaction_id: str) -> Transaction:
    transaction = db.scalar(
        select(Transaction)
        .options(selectinload(Transaction.ledger_entries), selectinload(Transaction.receipt))
        .where(Transaction.id == transaction_id, Transaction.user_id == user_id)
    )
    if transaction is None:
        raise APIError(404, "transaction_not_found", "The transaction could not be found.")
    return transaction


def find_idempotent_transaction(
    db: Session, user_id: str, idempotency_key: str
) -> Transaction | None:
    return db.scalar(
        select(Transaction)
        .options(selectinload(Transaction.ledger_entries), selectinload(Transaction.receipt))
        .where(
            Transaction.user_id == user_id,
            Transaction.idempotency_key == idempotency_key,
        )
    )


def create_transaction(
    db: Session,
    *,
    user: User,
    quote: TransactionQuote,
    idempotency_key: str,
) -> Transaction:
    now = datetime.now(UTC)
    if quote.status != "active":
        raise APIError(409, "quote_unavailable", "This transaction quote is no longer active.")
    if as_utc(quote.expires_at) <= now:
        quote.status = "expired"
        db.flush()
        raise APIError(409, "quote_expired", "The transaction quote has expired.")
    source = owned_product(db, user.id, quote.source_product_id)
    target = owned_product(db, user.id, quote.target_product_id)
    if source.balance_minor < quote.total_debit_minor:
        raise APIError(422, "insufficient_funds", "The savings balance is not sufficient.")
    if target.balance_minor < quote.amount_minor:
        raise APIError(
            422,
            "amount_exceeds_debt",
            "The amount cannot be greater than the outstanding balance.",
        )
    _ensure_daily_limit(db, user_id=user.id, amount_minor=quote.amount_minor, now=now)

    transaction = Transaction(
        id=str(uuid4()),
        reference=f"TMR-TX-{now:%Y%m%d}-{uuid4().hex[:6].upper()}",
        user_id=user.id,
        quote_id=quote.id,
        kind=quote.kind,
        source_product_id=quote.source_product_id,
        target_product_id=quote.target_product_id,
        amount_minor=quote.amount_minor,
        fee_minor=quote.fee_minor,
        currency=quote.currency,
        status="completed" if quote.execution == "immediate" else "pending",
        scheduled_for=quote.scheduled_for,
        idempotency_key=idempotency_key,
        created_at=now,
        completed_at=now if quote.execution == "immediate" else None,
    )
    quote.status = "consumed"
    db.add(transaction)

    if quote.execution == "immediate":
        source.balance_minor -= quote.total_debit_minor
        target.balance_minor -= quote.amount_minor
        transaction.ledger_entries = [
            LedgerEntry(
                id=str(uuid4()),
                product_id=source.id,
                account_code=f"customer:savings:{source.id}",
                direction="debit",
                amount_minor=quote.amount_minor,
                balance_after_minor=source.balance_minor,
                created_at=now,
            ),
            LedgerEntry(
                id=str(uuid4()),
                product_id=target.id,
                account_code=f"customer:{target.type}:{target.id}",
                direction="credit",
                amount_minor=quote.amount_minor,
                balance_after_minor=target.balance_minor,
                created_at=now,
            ),
        ]
        transaction.receipt = Receipt(
            id=str(uuid4()),
            user_id=user.id,
            file_name=f"{transaction.reference}.pdf",
            mime_type="application/pdf",
            content=build_transaction_receipt_pdf(
                reference=transaction.reference,
                customer=f"{user.first_name} {user.last_name}",
                transaction_kind="Own product transfer",
                source=f"{source.title} {source.account_number_masked}",
                target=f"{target.title} {target.account_number_masked}",
                amount=f"{quote.amount_minor / 100:,.2f} SEK",
                completed_date=f"{now:%Y-%m-%d}",
            ),
            created_at=now,
        )
    db.flush()
    return transaction


def cancel_transaction(transaction: Transaction) -> Transaction:
    if transaction.kind != "mortgageExtraPayment" or transaction.status != "pending":
        raise APIError(409, "transaction_not_cancellable", "This transaction cannot be cancelled.")
    transaction.status = "cancelled"
    transaction.cancelled_at = datetime.now(UTC)
    return transaction


def _ensure_daily_limit(
    db: Session,
    *,
    user_id: str,
    amount_minor: int,
    now: datetime,
) -> None:
    """Reject confirmed/scheduled customer debits over the demo's daily cap.

    Completed transfers and still-pending extra payments both reserve capacity;
    cancelled and failed work does not. Keeping the calculation in Python after
    a scoped database fetch avoids timezone-specific SQL differences between
    SQLite rehearsal data and PostgreSQL deployment tests.
    """

    active_transactions = db.scalars(
        select(Transaction).where(
            Transaction.user_id == user_id,
            Transaction.status.in_(("pending", "completed")),
        )
    ).all()
    reserved_today = sum(
        transaction.amount_minor
        for transaction in active_transactions
        if as_utc(transaction.created_at).date() == now.date()
    )
    if reserved_today + amount_minor > DAILY_TRANSACTION_LIMIT_MINOR:
        raise APIError(
            422,
            "daily_limit_exceeded",
            "The daily simulation limit would be exceeded.",
        )
