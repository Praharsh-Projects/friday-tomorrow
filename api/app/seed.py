from __future__ import annotations

import argparse
from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import Base, create_database_engine, create_session_factory
from app.models import (
    CaseMessage,
    Document,
    DocumentChunk,
    LedgerEntry,
    Notice,
    OutboxEvent,
    Preference,
    Product,
    Receipt,
    SupportCase,
    SupportCategory,
    Transaction,
    TransactionQuote,
    User,
)
from app.pdf_fixture import build_customer_pdf, build_transaction_receipt_pdf
from app.security import hash_pin

DEMO_EMAIL = "demo@tomorrow.se"
DEMO_PIN = "1978"
DEMO_USER_ID = "11111111-1111-4111-8111-111111111111"


def dt(day: int, hour: int = 9) -> datetime:
    return datetime(2026, 7, day, hour, 0, tzinfo=UTC)


def seed_database(db: Session, *, reset: bool = False) -> bool:
    engine = db.get_bind()
    if reset:
        db.rollback()
        db.expunge_all()
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
    elif db.scalar(select(User.id).where(User.email == DEMO_EMAIL)) is not None:
        changed = _seed_transaction_demo(db)
        changed = _seed_document_chunks(db) or changed
        if changed:
            db.commit()
        return changed

    user = User(
        id=DEMO_USER_ID,
        email=DEMO_EMAIL,
        pin_hash=hash_pin(DEMO_PIN),
        first_name="Elin",
        last_name="Andersson",
        personal_number_masked="900101-XXXX",
        phone_masked="+46 70 *** ** 42",
        created_at=dt(1),
        updated_at=dt(1),
    )
    user.preferences = Preference(
        user_id=DEMO_USER_ID,
        language="sv",
        email_notifications=True,
        push_notifications=True,
        updated_at=dt(1),
    )
    db.add(user)

    products = [
        Product(
            id="prod-mortgage",
            user_id=DEMO_USER_ID,
            type="mortgage",
            title="Bolån",
            account_number_masked="**** 4821",
            balance_minor=224_500_000,
            currency="SEK",
            interest_rate_bps=389,
            next_payment_minor=1_245_000,
            next_payment_date=date(2026, 8, 28),
            description="Ditt bolån med bunden och rörlig räntedel.",
            details_json={
                "loanToValuePercent": 62,
                "amortizationMinor": 375000,
                "interestBinding": "3 months",
            },
            created_at=dt(1, 10),
        ),
        Product(
            id="prod-credit",
            user_id=DEMO_USER_ID,
            type="credit",
            title="Flexkredit",
            account_number_masked="**** 7304",
            balance_minor=1_245_000,
            currency="SEK",
            interest_rate_bps=1690,
            available_credit_minor=3_755_000,
            credit_limit_minor=5_000_000,
            next_payment_minor=62_300,
            next_payment_date=date(2026, 8, 25),
            description="En flexibel kredit för planerade och oväntade utgifter.",
            details_json={"minimumPaymentPercent": 5, "billingDay": 25},
            created_at=dt(1, 11),
        ),
        Product(
            id="prod-savings",
            user_id=DEMO_USER_ID,
            type="savings",
            title="Målsparande",
            account_number_masked="**** 1198",
            balance_minor=18_475_000,
            currency="SEK",
            interest_rate_bps=265,
            description="Ett tryggt sparande med fria uttag.",
            details_json={"goalMinor": 25000000, "depositProtection": True},
            created_at=dt(1, 12),
        ),
    ]
    db.add_all(products)

    documents = [
        _document(
            "doc-mortgage-terms",
            "prod-mortgage",
            "Uppdaterade bolånevillkor",
            "terms",
            8,
            True,
            "Bolån",
            (
                "Villkoren innehåller din aktuella ränta och amorteringsplan. Räntan "
                "kan ändras när en ny ränteperiod börjar. "
                "Bekräfta att du har läst dokumentet i appen."
            ),
            "AKTUELL BOLÅNERÄNTA",
            "3.89%",
        ),
        _document(
            "doc-credit-statement",
            "prod-credit",
            "Kreditbesked juni 2026",
            "statement",
            4,
            False,
            "Flexkredit",
            (
                "Beskedet sammanfattar utnyttjad kredit, tillgängligt belopp "
                "och nästa minimibetalning."
            ),
            "AVAILABLE CREDIT",
            "37,550 SEK",
        ),
        _document(
            "doc-savings-statement",
            "prod-savings",
            "Årsbesked för sparande",
            "statement",
            2,
            False,
            "Målsparande",
            "Årsbeskedet visar saldo, intjänad ränta och kontrolluppgifter för ditt sparkonto.",
            "ACCOUNT BALANCE",
            "184,750 SEK",
        ),
        _document(
            "doc-privacy-terms",
            None,
            "Så hanterar vi dina uppgifter",
            "conditions",
            1,
            True,
            "Kundvillkor",
            (
                "En tydlig översikt över hur dina personuppgifter används för "
                "att leverera och förbättra tjänsten."
            ),
            "VERSION",
            "July 2026",
            acknowledged_at=dt(3),
        ),
    ]
    db.add_all(documents)
    db.flush()
    _seed_document_chunks(db)

    db.add_all(
        [
            Notice(
                id="notice-rate",
                user_id=DEMO_USER_ID,
                title="Din bolåneränta uppdateras",
                body="Från den 28 augusti gäller en ny ränta. Läs villkoren och bekräfta i appen.",
                kind="action_required",
                published_at=dt(9, 8),
                acknowledgement_required=True,
                action_path="/documents/doc-mortgage-terms",
            ),
            Notice(
                id="notice-service",
                user_id=DEMO_USER_ID,
                title="Snabbare svar i meddelanden",
                body="Du kan nu följa ditt ärende och svara direkt i Tomorrow.",
                kind="important",
                published_at=dt(7, 14),
                read_at=dt(8, 10),
                acknowledgement_required=False,
                action_path="/support",
            ),
            Notice(
                id="notice-summer",
                user_id=DEMO_USER_ID,
                title="Öppettider i sommar",
                body="Kundservice har öppet vardagar 09.00-16.00 under juli.",
                kind="info",
                published_at=dt(5, 9),
                acknowledgement_required=False,
            ),
        ]
    )

    categories = [
        SupportCategory(
            id="cat-loan",
            label_sv="Lån och ränta",
            label_en="Loans and interest",
            description_sv="Frågor om bolån, ränta och amortering.",
            description_en="Questions about mortgages, rates and repayments.",
            keywords_json=["lån", "loan", "ränta", "interest", "amortering", "mortgage"],
            sort_order=1,
        ),
        SupportCategory(
            id="cat-credit",
            label_sv="Kredit",
            label_en="Credit",
            description_sv="Frågor om kredit, limit och betalning.",
            description_en="Questions about credit, limits and payments.",
            keywords_json=["kredit", "credit", "limit", "betalning", "payment", "faktura"],
            sort_order=2,
        ),
        SupportCategory(
            id="cat-savings",
            label_sv="Sparande",
            label_en="Savings",
            description_sv="Frågor om sparkonto, saldo och ränta.",
            description_en="Questions about savings, balances and interest.",
            keywords_json=["spar", "savings", "saldo", "balance", "insättning", "deposit"],
            sort_order=3,
        ),
        SupportCategory(
            id="cat-documents",
            label_sv="Dokument och villkor",
            label_en="Documents and terms",
            description_sv="Hjälp med besked, dokument och villkor.",
            description_en="Help with statements, documents and terms.",
            keywords_json=["dokument", "document", "villkor", "terms", "besked", "pdf"],
            sort_order=4,
        ),
        SupportCategory(
            id="cat-other",
            label_sv="Övrigt",
            label_en="Something else",
            description_sv="Allt annat som vi kan hjälpa dig med.",
            description_en="Anything else we can help you with.",
            keywords_json=[],
            sort_order=5,
        ),
    ]
    db.add_all(categories)
    db.flush()

    case = SupportCase(
        id="case-interest",
        case_number="TMR-2026-0001",
        user_id=DEMO_USER_ID,
        category_id="cat-loan",
        subject="Fråga om min nya ränta",
        description="Jag vill förstå hur den nya räntan påverkar nästa månads betalning.",
        status="in_progress",
        created_at=dt(8, 11),
        updated_at=dt(9, 10),
    )
    db.add(case)
    db.add_all(
        [
            CaseMessage(
                id="message-customer-1",
                case_id=case.id,
                sender="customer",
                body="Kan ni förklara skillnaden i kronor?",
                created_at=dt(8, 11),
            ),
            CaseMessage(
                id="message-support-1",
                case_id=case.id,
                sender="support",
                body="Absolut, vi räknar på det och återkommer senast i morgon.",
                created_at=dt(9, 10),
            ),
        ]
    )
    db.flush()
    _seed_transaction_demo(db)
    db.commit()
    return True


def _seed_transaction_demo(db: Session) -> bool:
    if db.get(Transaction, "txn-seeded-transfer") is not None:
        return False
    quote = TransactionQuote(
        id="quote-seeded-transfer",
        user_id=DEMO_USER_ID,
        kind="ownProductTransfer",
        source_product_id="prod-savings",
        target_product_id="prod-credit",
        amount_minor=250_000,
        fee_minor=0,
        total_debit_minor=250_000,
        currency="SEK",
        execution="immediate",
        scheduled_for=None,
        status="consumed",
        created_at=dt(6, 8),
        expires_at=dt(6, 9),
    )
    # Flush the referenced quote first so PostgreSQL can satisfy the
    # transaction's immediate foreign-key check. SQLite's local demo does not
    # expose this ordering requirement reliably.
    db.add(quote)
    db.flush()
    transaction = Transaction(
        id="txn-seeded-transfer",
        reference="TMR-TX-0001",
        user_id=DEMO_USER_ID,
        quote_id=quote.id,
        kind=quote.kind,
        source_product_id=quote.source_product_id,
        target_product_id=quote.target_product_id,
        amount_minor=quote.amount_minor,
        fee_minor=0,
        currency="SEK",
        status="completed",
        scheduled_for=None,
        idempotency_key="seeded-transfer",
        created_at=dt(6, 8),
        completed_at=dt(6, 8),
    )
    transaction.ledger_entries = [
        LedgerEntry(
            id="ledger-seeded-debit",
            product_id="prod-savings",
            account_code="customer:savings:prod-savings",
            direction="debit",
            amount_minor=250_000,
            balance_after_minor=18_475_000,
            created_at=dt(6, 8),
        ),
        LedgerEntry(
            id="ledger-seeded-credit",
            product_id="prod-credit",
            account_code="customer:credit:prod-credit",
            direction="credit",
            amount_minor=250_000,
            balance_after_minor=1_245_000,
            created_at=dt(6, 8),
        ),
    ]
    transaction.receipt = Receipt(
        id="receipt-seeded-transfer",
        user_id=DEMO_USER_ID,
        file_name="TMR-TX-0001.pdf",
        mime_type="application/pdf",
        content=build_transaction_receipt_pdf(
            reference="TMR-TX-0001",
            customer="Elin Andersson",
            transaction_kind="Own product transfer",
            source="Målsparande **** 1198",
            target="Flexkredit **** 7304",
            amount="2,500.00 SEK",
            completed_date="2026-07-06",
        ),
        created_at=dt(6, 8),
    )
    db.add(transaction)
    db.add(
        OutboxEvent(
            id="outbox-seeded-transfer",
            user_id=DEMO_USER_ID,
            event_type="transaction.created",
            entity_type="transaction",
            entity_id=transaction.id,
            payload_json={"kind": transaction.kind, "status": transaction.status},
            status="processed",
            attempts=1,
            processed_at=dt(6, 8),
            created_at=dt(6, 8),
        )
    )
    db.flush()
    return True


def _seed_document_chunks(db: Session) -> bool:
    chunks = (
        (
            "chunk-mortgage-brief",
            "doc-mortgage-terms",
            1,
            "Kort om villkoren / In brief",
            "[[sv]]Bolånevillkoren innehåller den aktuella räntan och "
            "amorteringsplanen. Läs och bekräfta dokumentet i Tomorrow."
            "[[en]]The mortgage terms contain the current interest rate and "
            "amortisation plan. Read and acknowledge the document in Tomorrow.",
        ),
        (
            "chunk-mortgage-rate",
            "doc-mortgage-terms",
            2,
            "Aktuell bolåneränta / Current interest rate",
            "[[sv]]Den aktuella bolåneräntan i dessa villkor är 3,89 procent. "
            "Räntan kan ändras när en ny ränteperiod börjar."
            "[[en]]The current mortgage interest rate in these terms is 3.89 percent. "
            "The rate can change when a new interest period begins.",
        ),
        (
            "chunk-credit-summary",
            "doc-credit-statement",
            1,
            "Kreditöversikt / Credit overview",
            "[[sv]]Beskedet sammanfattar utnyttjad kredit, tillgänglig kredit och "
            "nästa minimibetalning."
            "[[en]]The statement summarises used credit, available credit and the "
            "next minimum payment.",
        ),
        (
            "chunk-credit-available",
            "doc-credit-statement",
            2,
            "Tillgänglig kredit / Available credit",
            "[[sv]]Tillgänglig kredit är 37 550 SEK i detta besked."
            "[[en]]Available credit is 37,550 SEK in this statement.",
        ),
        (
            "chunk-savings-summary",
            "doc-savings-statement",
            1,
            "Sparöversikt / Savings overview",
            "[[sv]]Årsbeskedet för sparande visar saldo, intjänad ränta och "
            "kontrolluppgifter."
            "[[en]]The annual savings statement shows the balance, earned interest and "
            "tax details.",
        ),
        (
            "chunk-savings-balance",
            "doc-savings-statement",
            2,
            "Kontosaldo / Account balance",
            "[[sv]]Kontosaldot i detta besked är 184 750 SEK."
            "[[en]]The account balance in this statement is 184,750 SEK.",
        ),
        (
            "chunk-privacy-summary",
            "doc-privacy-terms",
            1,
            "Så använder vi information / How we use information",
            "[[sv]]Detta villkor förklarar hur personuppgifter används för att leverera "
            "och förbättra tjänsten."
            "[[en]]This condition explains how personal information is used to deliver and "
            "improve the service.",
        ),
    )
    changed = False
    for chunk_id, document_id, ordinal, section, text in chunks:
        if db.get(DocumentChunk, chunk_id) is None:
            db.add(
                DocumentChunk(
                    id=chunk_id,
                    document_id=document_id,
                    ordinal=ordinal,
                    page=1,
                    section=section,
                    text=text,
                )
            )
            changed = True
    if changed:
        db.flush()
    return changed


def _document(
    document_id: str,
    product_id: str | None,
    title: str,
    category: str,
    day: int,
    requires_acknowledgement: bool,
    product_name: str,
    summary: str,
    detail_label: str,
    detail_value: str,
    *,
    acknowledged_at: datetime | None = None,
) -> Document:
    return Document(
        id=document_id,
        user_id=DEMO_USER_ID,
        product_id=product_id,
        title=title,
        category=category,
        published_at=dt(day),
        requires_acknowledgement=requires_acknowledgement,
        acknowledged_at=acknowledged_at,
        file_name=f"{document_id}.pdf",
        mime_type="application/pdf",
        content=build_customer_pdf(
            title=title,
            product=product_name,
            customer="Elin Andersson",
            published_date=f"2026-07-{day:02d}",
            reference=document_id.upper(),
            summary=summary,
            detail_label=detail_label,
            detail_value=detail_value,
        ),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the Tomorrow demo database")
    parser.add_argument("--reset", action="store_true", help="Drop all data before seeding")
    args = parser.parse_args()
    settings = get_settings()
    engine = create_database_engine(settings.database_url)
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    with factory() as db:
        changed = seed_database(db, reset=args.reset)
    action = "reset and seeded" if args.reset else "seeded" if changed else "already seeded"
    print(f"Tomorrow demo database {action}. Account: {DEMO_EMAIL} / PIN {DEMO_PIN}")


if __name__ == "__main__":
    main()
