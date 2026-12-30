import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from utils.bill_text import bill_parts

NORMAL = ParagraphStyle("normal", fontName="Helvetica", fontSize=10, leading=14)
RIGHT = ParagraphStyle("right", parent=NORMAL, alignment=TA_RIGHT)
CENTER = ParagraphStyle("center", parent=NORMAL, alignment=TA_CENTER)
NAME = ParagraphStyle("name", parent=CENTER, fontName="Helvetica-Bold", fontSize=16, leading=20)
BOLD = ParagraphStyle("bold", parent=NORMAL, fontName="Helvetica-Bold")
BOLD_RIGHT = ParagraphStyle("boldright", parent=BOLD, alignment=TA_RIGHT)
TITLE = ParagraphStyle("title", parent=CENTER, fontName="Helvetica-Bold", fontSize=12)
SMALL = ParagraphStyle("small", parent=CENTER, fontSize=8, leading=11)


def _p(text, style=NORMAL):
    return Paragraph(escape(text).replace("\n", "<br/>"), style)


def _two_sides(left, right, width):
    table = Table([[_p(left), _p(right, RIGHT)]], colWidths=[width * 0.6, width * 0.4])
    table.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    return table


def generate_pdf(bill) -> bytes:
    parts = bill_parts(bill)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm,
                            leftMargin=3 * cm, rightMargin=2.5 * cm, title=parts["ref"])
    width = doc.width - 12  # the page frame pads 6pt on each side
    gap = Spacer(1, 0.3 * cm)

    if parts["name"]:
        story = [_p(parts["name"], NAME)] + [_p(line, CENTER) for line in parts["head"]]
        story += [Spacer(1, 0.2 * cm), HRFlowable(width=width, thickness=1, color=colors.black)]
    else:
        story = [Spacer(1, 3 * cm)]  # no details saved yet: leave room for a letterhead
    story += [gap, _p(parts["title"], TITLE), gap,
              _two_sides(parts["ref"], parts["date"], width), gap]
    story += [_p(line) for line in parts["to"]]
    story += [gap, _p("Dear Sir,"), gap]
    story += [_p(line) for line in parts["intro"]]
    story += [gap, _p(parts["lead"]), gap]

    # One table row per item, so long bills continue on the next page.
    rows = [[_p(parts["columns"][0], BOLD), _p(parts["columns"][1], BOLD_RIGHT)]]
    rows += [[_p(text), _p(amount, RIGHT)] for amount, text in parts["items"]]
    rows.append([_p(parts["total_words"]), _p(parts["total"], RIGHT)])
    items = Table(rows, colWidths=[width - 3.5 * cm, 3.5 * cm], repeatRows=1)
    items.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.5, colors.black),
        ("LINEAFTER", (0, 0), (0, -1), 0.5, colors.black),
        ("LINEABOVE", (0, -1), (-1, -1), 0.5, colors.black),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story += [items, Spacer(1, 0.4 * cm)]
    story += [_p(line) for line in parts["pay"]]
    story += [gap]
    story += [_p(line) for line in parts["account"]]
    if parts["tax_note"]:
        story += [gap, _p(parts["tax_note"])]

    def footer(canvas, _doc):  # fixed at the bottom of every page
        canvas.setFont("Helvetica", 8)
        canvas.drawCentredString(A4[0] / 2, 1.2 * cm, parts["footer"])

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
