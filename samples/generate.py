"""Regenerate the synthetic PDFs used by the MVP demo.

Requires reportlab: python -m pip install reportlab
"""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas


HERE = Path(__file__).resolve().parent
PAGE_SIZE = landscape(A4)
TEAL = colors.HexColor("#087F82")
GRAY = colors.HexColor("#53636A")


def heading(pdf: canvas.Canvas, subtitle: str) -> None:
    pdf.setFillColor(TEAL)
    pdf.rect(0, PAGE_SIZE[1] - 9, PAGE_SIZE[0], 9, fill=1, stroke=0)
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(58, 540, "SYNTHETIC LEVEL 2 FLOOR PLAN")
    pdf.setFillColor(GRAY)
    pdf.setFont("Helvetica", 10)
    pdf.drawString(58, 521, subtitle)
    pdf.drawRightString(784, 540, "DEMO ONLY")


def drawing(path: Path, door_width_mm: int, shift_pt: int = 0) -> None:
    pdf = canvas.Canvas(str(path), pagesize=PAGE_SIZE, invariant=1)
    pdf.translate(shift_pt, shift_pt)
    heading(pdf, "Architectural drawing A-102 | all dimensions are illustrative")

    pdf.setStrokeColor(colors.black)
    pdf.setLineWidth(2)
    pdf.rect(80, 132, 680, 348, fill=0, stroke=1)
    pdf.setLineWidth(1.5)
    pdf.line(285, 132, 285, 480)
    pdf.line(510, 132, 510, 480)
    pdf.line(80, 300, 285, 300)
    pdf.line(510, 300, 760, 300)
    # The gap in this partition represents door D-204.
    pdf.line(285, 300, 360, 300)
    pdf.line(418, 300, 510, 300)
    pdf.line(360, 300, 360, 355)
    pdf.arc(360, 300, 470, 410, startAng=180, extent=55)

    pdf.setFillColor(GRAY)
    pdf.setFont("Helvetica", 11)
    for x, label in ((170, "ROOM 201"), (385, "ROOM 204"), (620, "ROOM 206")):
        pdf.drawCentredString(x, 390, label)
    for x, label in ((170, "ROOM 202"), (385, "CORRIDOR"), (620, "ROOM 205")):
        pdf.drawCentredString(x, 205, label)

    pdf.setFillColor(TEAL)
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawCentredString(390, 278, "D-204")
    pdf.setFillColor(colors.black)
    pdf.setFont("Helvetica", 11)
    pdf.drawCentredString(390, 259, f"Clear opening: {door_width_mm} mm")

    pdf.setStrokeColor(GRAY)
    pdf.setLineWidth(0.7)
    pdf.line(58, 95, 784, 95)
    pdf.setFillColor(GRAY)
    pdf.setFont("Helvetica", 9)
    pdf.drawString(58, 76, "A-102  |  Level 2  |  Synthetic demonstration document")
    pdf.drawRightString(784, 76, "Scale: illustrative  |  1 of 1")
    pdf.save()


def specification(path: Path) -> None:
    pdf = canvas.Canvas(str(path), pagesize=A4, invariant=1)
    width, height = A4
    pdf.setFillColor(TEAL)
    pdf.rect(0, height - 9, width, 9, fill=1, stroke=0)
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(55, height - 65, "DOOR SCHEDULE EXTRACT")
    pdf.setFillColor(GRAY)
    pdf.setFont("Helvetica", 10)
    pdf.drawString(55, height - 85, "Synthetic supporting document for the revision intelligence demo")

    pdf.setStrokeColor(GRAY)
    pdf.line(55, height - 125, width - 55, height - 125)
    pdf.setFillColor(colors.black)
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(55, height - 153, "Door D-204")
    pdf.setFont("Helvetica", 11)
    pdf.drawString(55, height - 179, "Specified clear opening: 900 mm")
    pdf.drawString(55, height - 201, "Location: Level 2 corridor to Room 204")
    pdf.drawString(55, height - 223, "Procurement item: D-204 door set")
    pdf.drawString(55, height - 245, "Planned order review: Week 12")
    pdf.setFillColor(GRAY)
    pdf.setFont("Helvetica", 9)
    pdf.drawString(55, 55, "DEMO ONLY - not a construction instruction")
    pdf.save()


if __name__ == "__main__":
    drawing(HERE / "original.pdf", 900)
    drawing(HERE / "revised.pdf", 800)
    drawing(HERE / "shifted-unchanged.pdf", 900, shift_pt=5)
    specification(HERE / "specification.pdf")
    print("Generated four synthetic PDFs in", HERE)
