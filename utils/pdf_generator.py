import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from utils.bill_text import bill_parts

NORMAL = ParagraphStyle("normal", fontName="Helvetica", fontSize=10, leading=14)
RIGHT = ParagraphStyle("right", parent=NORMAL, alignment=TA_RIGHT)
CENTER = ParagraphStyle("center", parent=NORMAL, alignment=TA_CENTER)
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

    letterhead = bill.get("letterhead")
    space = 3 * cm  # blank space for pre-printed paper
    if letterhead:
        image = ImageReader(io.BytesIO(letterhead))
        image_width, image_height = image.getSize()
        head_width = 19 * cm
        head_height = head_width * image_height / image_width
        head_top = A4[1] - 0.8 * cm
        # Start the text just below the letterhead (top margin + frame padding).
        space = max(0.8 * cm + head_height - 2 * cm - 6 + 0.5 * cm, 0)
    story = [Spacer(1, space)]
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

    def footer(canvas, _doc):  # fixed at the bottom of every page
        canvas.setFont("Helvetica", 8)
        canvas.drawCentredString(A4[0] / 2, 1.2 * cm, parts["footer"])

    def first_page(canvas, _doc):
        if letterhead:
            canvas.drawImage(image, (A4[0] - head_width) / 2, head_top - head_height,
                             head_width, head_height)
        footer(canvas, _doc)

    doc.build(story, onFirstPage=first_page, onLaterPages=footer)
    return buf.getvalue()
