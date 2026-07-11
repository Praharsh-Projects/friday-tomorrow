from __future__ import annotations

from datetime import UTC, datetime
from io import BytesIO

from pypdf import PdfReader

from app.document_receipt import (
    acknowledgement_receipt_id,
    build_acknowledgement_receipt_pdf,
    document_sha256,
)


def test_acknowledgement_receipt_is_deterministic_and_readable() -> None:
    content = b"fictional exact document bytes"
    acknowledged_at = datetime(2026, 7, 10, 18, 30, tzinfo=UTC)
    digest = document_sha256(content)
    receipt_id = acknowledgement_receipt_id(
        user_id="user-1",
        document_id="doc-1",
        acknowledged_at=acknowledged_at,
        document_hash=digest,
    )
    pdf = build_acknowledgement_receipt_pdf(
        receipt_id=receipt_id,
        document_title="Mortgage terms",
        customer="Elin Andersson",
        acknowledged_at=acknowledged_at,
        document_hash=digest,
        language="en",
    )

    assert receipt_id == acknowledgement_receipt_id(
        user_id="user-1",
        document_id="doc-1",
        acknowledged_at=acknowledged_at,
        document_hash=digest,
    )
    assert pdf.startswith(b"%PDF")
    text = PdfReader(BytesIO(pdf)).pages[0].extract_text()
    assert "Acknowledgement receipt" in text
    assert receipt_id in text
    assert "Mortgage terms" in text
    assert digest[:32] in text
    assert "Fictional data" in text
