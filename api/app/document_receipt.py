from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from io import BytesIO
from typing import Literal

from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

YELLOW = HexColor("#F5CB5C")
LIGHT_GRAY = HexColor("#F3F3F1")
MID_GRAY = HexColor("#696969")


def document_sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def acknowledgement_receipt_id(
    *,
    user_id: str,
    document_id: str,
    acknowledged_at: datetime,
    document_hash: str,
) -> str:
    value = (
        f"{user_id}:{document_id}:{_utc(acknowledged_at).isoformat()}:{document_hash}"
    ).encode()
    return f"TMR-ACK-{hashlib.sha256(value).hexdigest()[:16].upper()}"


def build_acknowledgement_receipt_pdf(
    *,
    receipt_id: str,
    document_title: str,
    customer: str,
    acknowledged_at: datetime,
    document_hash: str,
    language: Literal["sv", "en"],
) -> bytes:
    labels = (
        {
            "title": "Bekräftelsekvitto",
            "status": "BEKRÄFTAT",
            "receipt": "KVITTO-ID",
            "time": "BEKRÄFTAT VID",
            "customer": "KUND",
            "document": "DOKUMENT",
            "hash": "DOKUMENTETS SHA-256",
            "body": "Detta kvitto visar att det exakta dokumentet bekräftades i Tomorrow.",
            "footer": "Fiktiva uppgifter - inga banktjänster är anslutna",
        }
        if language == "sv"
        else {
            "title": "Acknowledgement receipt",
            "status": "ACKNOWLEDGED",
            "receipt": "RECEIPT ID",
            "time": "ACKNOWLEDGED AT",
            "customer": "CUSTOMER",
            "document": "DOCUMENT",
            "hash": "DOCUMENT SHA-256",
            "body": "This receipt proves that the exact document was acknowledged in Tomorrow.",
            "footer": "Fictional data - no banking services are connected",
        }
    )
    buffer = BytesIO()
    width, height = A4
    canvas = Canvas(buffer, pagesize=A4, invariant=1, pageCompression=1)
    canvas.setTitle(f"{labels['title']} {receipt_id}")
    canvas.setAuthor("friday / tomorrow")
    canvas.setSubject("Fictional document acknowledgement receipt")

    canvas.setFillColor(black)
    canvas.rect(0, height - 158, width, 158, stroke=0, fill=1)
    canvas.setFillColor(YELLOW)
    canvas.rect(42, height - 48, 54, 5, stroke=0, fill=1)
    canvas.setFillColor(white)
    canvas.setFont("Helvetica", 10)
    canvas.drawString(42, height - 72, "FRIDAY / TOMORROW")
    canvas.setFont("Helvetica", 25)
    canvas.drawString(42, height - 120, labels["title"])
    canvas.setFont("Helvetica", 9)
    canvas.drawRightString(width - 42, height - 72, labels["status"])

    y = height - 216
    _label_value(canvas, 42, y, labels["receipt"], receipt_id)
    _label_value(
        canvas,
        315,
        y,
        labels["time"],
        _utc(acknowledged_at).strftime("%Y-%m-%d %H:%M UTC"),
    )
    canvas.setStrokeColor(HexColor("#D6D6D2"))
    canvas.line(42, y - 44, width - 42, y - 44)

    y -= 98
    _label_value(canvas, 42, y, labels["customer"], customer)
    _label_value(canvas, 315, y, labels["document"], document_title)

    box_y = y - 166
    canvas.setFillColor(LIGHT_GRAY)
    canvas.roundRect(42, box_y, width - 84, 108, 6, stroke=0, fill=1)
    canvas.setFillColor(MID_GRAY)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(62, box_y + 78, labels["hash"])
    canvas.setFillColor(black)
    canvas.setFont("Courier", 8)
    canvas.drawString(62, box_y + 49, document_hash[:32])
    canvas.drawString(62, box_y + 32, document_hash[32:])
    canvas.setFillColor(YELLOW)
    canvas.circle(width - 72, box_y + 54, 8, stroke=0, fill=1)

    canvas.setFillColor(black)
    canvas.setFont("Helvetica", 12)
    canvas.drawString(42, box_y - 50, labels["body"])

    canvas.setStrokeColor(HexColor("#D6D6D2"))
    canvas.line(42, 65, width - 42, 65)
    canvas.setFillColor(MID_GRAY)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(42, 45, labels["footer"])
    canvas.drawRightString(width - 42, 45, "friday / tomorrow   1 / 1")
    canvas.showPage()
    canvas.save()
    return buffer.getvalue()


def _label_value(canvas: Canvas, x: float, y: float, label: str, value: str) -> None:
    canvas.setFillColor(MID_GRAY)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(x, y, label)
    canvas.setFillColor(black)
    canvas.setFont("Helvetica", 10)
    canvas.drawString(x, y - 23, value[:42])


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
