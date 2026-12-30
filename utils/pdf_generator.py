import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from utils.bill_text import bill_parts

NORMAL = ParagraphStyle("normal", fontName="Helvetica", fontSize=10, leading=14)
RIGHT = ParagraphStyle("right", parent=NORMAL, alignment=TA_RIGHT)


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

    story = [Spacer(1, 3 * cm),  # letterhead space
             _two_sides(parts["ref"], parts["date"], width), gap]
    story += [_p(line) for line in parts["to"]]
    story += [gap, _p("Dear Sir,"), gap]
    story += [_p(line) for line in parts["intro"]]
    story += [gap, _p(parts["lead"]), gap]

    # One table row per item, so long bills continue on the next page.
    rows = [[_p(text), _p(amount, RIGHT)] for amount, text in parts["items"]]
    rows.append([_p(parts["total_words"]), _p(parts["total"], RIGHT)])
    items = Table(rows, colWidths=[width - 3.5 * cm, 3.5 * cm])
    items.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.5, colors.black),
        ("LINEAFTER", (0, 0), (0, -1), 0.5, colors.black),
        ("LINEABOVE", (0, -1), (-1, -1), 0.5, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story += [items, Spacer(1, 0.4 * cm)]
    story += [_p(line) for line in parts["pay"]]
    story += [gap]
    story += [_p(line) for line in parts["account"]]
    story += [Spacer(1, 0.5 * cm), _two_sides("Thanks,", "Yours,", width)]

    doc.build(story)
    return buf.getvalue()
