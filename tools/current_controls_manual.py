"""Render the current player manual from the same text shipped in MO2."""
from html import escape
from io import BytesIO

from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph


def render_manual(text):
    title, subtitle, content = text.split("\n", 2)
    pages = content.strip().removeprefix("# ").split("\n# ")
    output = BytesIO()
    pdf = Canvas(output, pagesize=letter, invariant=True)
    pdf.setTitle(title + " | Filthy Flashlight")
    pdf.setAuthor("Filthy Casuals | Native controls by KUPOkinz")
    ink, green = HexColor("#193c30"), HexColor("#254b3a")
    body = ParagraphStyle("body", fontName="Helvetica", fontSize=11.5, leading=16, textColor=ink)
    links = {
        "Kupo's controls": "https://discord.com/channels/1570233209462194208/1570243281382670581",
        "TTR 1.2 announcement": "https://discord.com/channels/1570233209462194208/1570238629832564858/1577439471266300037",
        "Filthy Flashlight release": "https://github.com/nikamigaming-create/filthy-casual-ttr/releases/tag/filthy-flashlight-v1.0.0",
    }
    for number, page in enumerate(pages, 1):
        heading, *sections = page.strip().split("\n## ")
        pdf.setFillColor(green)
        pdf.rect(0, 684, 612, 108, fill=1, stroke=0)
        pdf.setFillColor(HexColor("#ffd39b"))
        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawString(44, 756, "FILTHY CASUALS   /   " + title.upper())
        pdf.setFillColorRGB(1, 1, 1)
        pdf.setFont("Helvetica-Bold", 25)
        pdf.drawString(44, 718, heading)
        y = 648
        for section in sections:
            label, paragraph = section.split("\n", 1)
            pdf.setFillColor(green)
            pdf.setFont("Helvetica-Bold", 14)
            pdf.drawString(44, y, label)
            para = Paragraph(escape(paragraph.strip()), body)
            _, height = para.wrap(523, 650)
            para.drawOn(pdf, 44, y - 11 - height)
            y -= height + 40
        if number == len(pages):
            x = 44
            pdf.setFillColor(green)
            pdf.setFont("Helvetica-Bold", 10)
            for label, url in links.items():
                width = pdf.stringWidth(label, "Helvetica-Bold", 10)
                pdf.drawString(x, y, label)
                pdf.linkURL(url, (x, y - 3, x + width, y + 12))
                x += width + 20
            y -= 12
        if y < 40:
            raise ValueError(f"Manual page {number} overflowed")
        pdf.setFont("Helvetica", 8)
        pdf.setFillColor(green)
        pdf.drawString(44, 27, subtitle)
        pdf.drawRightString(568, 27, f"{number} / {len(pages)}")
        pdf.showPage()
    pdf.save()
    return output.getvalue()
