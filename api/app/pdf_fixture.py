from __future__ import annotations

from io import BytesIO

from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

YELLOW = HexColor("#F5CB5C")
LIGHT_GRAY = HexColor("#F3F3F1")
MID_GRAY = HexColor("#696969")


def build_customer_pdf(
    *,
    title: str,
    product: str,
    customer: str,
    published_date: str,
    reference: str,
    summary: str,
    detail_label: str,
    detail_value: str,
) -> bytes:
    """Create a deterministic, polished one-page PDF fixture in memory."""
    buffer = BytesIO()
    width, height = A4
    canvas = Canvas(buffer, pagesize=A4, invariant=1, pageCompression=1)
    canvas.setTitle(title)
    canvas.setAuthor("friday / tomorrow")
    canvas.setSubject("Fictional customer document for an interview concept")

    canvas.setFillColor(black)
    canvas.rect(0, height - 166, width, 166, stroke=0, fill=1)
    canvas.setFillColor(YELLOW)
    canvas.rect(42, height - 48, 54, 5, stroke=0, fill=1)
    canvas.setFillColor(white)
    canvas.setFont("Helvetica", 10)
    canvas.drawString(42, height - 72, "FRIDAY / TOMORROW")
    canvas.setFont("Helvetica", 9)
    canvas.drawRightString(width - 42, height - 72, "UNOFFICIAL INTERVIEW CONCEPT")
    canvas.setFont("Helvetica", 25)
    canvas.drawString(42, height - 121, title)
    canvas.setFont("Helvetica", 11)
    canvas.setFillColor(HexColor("#D5D5D5"))
    canvas.drawString(42, height - 145, product)

    top = height - 205
    canvas.setFillColor(MID_GRAY)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(42, top, "CUSTOMER")
    canvas.drawString(240, top, "PUBLISHED")
    canvas.drawString(405, top, "REFERENCE")
    canvas.setFillColor(black)
    canvas.setFont("Helvetica", 11)
    canvas.drawString(42, top - 20, customer)
    canvas.drawString(240, top - 20, published_date)
    canvas.drawString(405, top - 20, reference)
    canvas.setStrokeColor(HexColor("#D6D6D2"))
    canvas.line(42, top - 38, width - 42, top - 38)

    canvas.setFillColor(black)
    canvas.setFont("Helvetica", 18)
    canvas.drawString(42, top - 82, "In brief")
    canvas.setFont("Helvetica", 11)
    text = canvas.beginText(42, top - 112)
    text.setLeading(17)
    for line in _wrap(summary, 78):
        text.textLine(line)
    canvas.drawText(text)

    box_y = top - 248
    canvas.setFillColor(LIGHT_GRAY)
    canvas.roundRect(42, box_y, width - 84, 86, 6, stroke=0, fill=1)
    canvas.setFillColor(MID_GRAY)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(62, box_y + 58, detail_label.upper())
    canvas.setFillColor(black)
    canvas.setFont("Helvetica", 17)
    canvas.drawString(62, box_y + 28, detail_value)
    canvas.setFillColor(YELLOW)
    canvas.circle(width - 72, box_y + 43, 8, stroke=0, fill=1)

    canvas.setFillColor(black)
    canvas.setFont("Helvetica", 13)
    canvas.drawString(42, box_y - 50, "What happens next?")
    canvas.setFont("Helvetica", 10)
    canvas.setFillColor(MID_GRAY)
    next_text = canvas.beginText(42, box_y - 76)
    next_text.setLeading(15)
    next_text.textLine("You can review this document in Tomorrow at any time.")
    next_text.textLine("Contact support in the app if anything is unclear.")
    canvas.drawText(next_text)

    canvas.setStrokeColor(HexColor("#D6D6D2"))
    canvas.line(42, 65, width - 42, 65)
    canvas.setFillColor(MID_GRAY)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(42, 45, "Fictional data - created for a Friday interview demonstration")
    canvas.drawRightString(width - 42, 45, "friday / tomorrow   1 / 1")

    canvas.showPage()
    canvas.save()
    return buffer.getvalue()


def build_transaction_receipt_pdf(
    *,
    reference: str,
    customer: str,
    transaction_kind: str,
    source: str,
    target: str,
    amount: str,
    completed_date: str,
) -> bytes:
    """Create a compact A4 receipt suitable for authenticated download."""
    buffer = BytesIO()
    width, height = A4
    canvas = Canvas(buffer, pagesize=A4, invariant=1, pageCompression=1)
    canvas.setTitle(f"Receipt {reference}")
    canvas.setAuthor("friday / tomorrow")
    canvas.setSubject("Fictional transaction receipt for an interview concept")

    canvas.setFillColor(black)
    canvas.rect(0, height - 150, width, 150, stroke=0, fill=1)
    canvas.setFillColor(YELLOW)
    canvas.rect(42, height - 48, 54, 5, stroke=0, fill=1)
    canvas.setFillColor(white)
    canvas.setFont("Helvetica", 10)
    canvas.drawString(42, height - 72, "FRIDAY / TOMORROW")
    canvas.setFont("Helvetica", 25)
    canvas.drawString(42, height - 116, "Transaction receipt")
    canvas.setFont("Helvetica", 9)
    canvas.drawRightString(width - 42, height - 72, "COMPLETED")

    y = height - 208
    canvas.setFillColor(MID_GRAY)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(42, y, "REFERENCE")
    canvas.drawString(315, y, "COMPLETED")
    canvas.setFillColor(black)
    canvas.setFont("Helvetica", 12)
    canvas.drawString(42, y - 22, reference)
    canvas.drawString(315, y - 22, completed_date)
    canvas.setStrokeColor(HexColor("#D6D6D2"))
    canvas.line(42, y - 42, width - 42, y - 42)

    y -= 92
    canvas.setFillColor(MID_GRAY)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(42, y, "CUSTOMER")
    canvas.drawString(315, y, "TRANSACTION TYPE")
    canvas.setFillColor(black)
    canvas.setFont("Helvetica", 11)
    canvas.drawString(42, y - 22, customer)
    canvas.drawString(315, y - 22, transaction_kind)

    box_y = y - 150
    canvas.setFillColor(LIGHT_GRAY)
    canvas.roundRect(42, box_y, width - 84, 92, 6, stroke=0, fill=1)
    canvas.setFillColor(MID_GRAY)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(62, box_y + 62, "AMOUNT")
    canvas.setFillColor(black)
    canvas.setFont("Helvetica", 22)
    canvas.drawString(62, box_y + 28, amount)
    canvas.setFillColor(YELLOW)
    canvas.circle(width - 72, box_y + 46, 8, stroke=0, fill=1)

    line_y = box_y - 55
    canvas.setFillColor(MID_GRAY)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(42, line_y, "FROM")
    canvas.drawString(315, line_y, "TO")
    canvas.setFillColor(black)
    canvas.setFont("Helvetica", 11)
    canvas.drawString(42, line_y - 22, source)
    canvas.drawString(315, line_y - 22, target)

    canvas.setStrokeColor(HexColor("#D6D6D2"))
    canvas.line(42, 65, width - 42, 65)
    canvas.setFillColor(MID_GRAY)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(42, 45, "Fictional transaction - no money has moved")
    canvas.drawRightString(width - 42, 45, "friday / tomorrow   1 / 1")
    canvas.showPage()
    canvas.save()
    return buffer.getvalue()


def _wrap(text: str, max_chars: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current: list[str] = []
    for word in words:
        candidate = " ".join([*current, word])
        if current and len(candidate) > max_chars:
            lines.append(" ".join(current))
            current = [word]
        else:
            current.append(word)
    if current:
        lines.append(" ".join(current))
    return lines
