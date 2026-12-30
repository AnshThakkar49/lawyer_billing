import io

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from utils.bill_text import bill_parts

FONT = "Century Gothic"
TEXT_WIDTH = Cm(15.5)


def generate_word(bill) -> bytes:
    parts = bill_parts(bill)
    doc = Document()

    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)  # A4
    section.top_margin = section.bottom_margin = Cm(2)
    section.left_margin, section.right_margin = Cm(3), Cm(2.5)

    style = doc.styles["Normal"]
    style.font.name = FONT
    style.font.size = Pt(10)
    style.element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
    style.paragraph_format.space_after = Pt(0)

    def para(text=""):
        return doc.add_paragraph(text)

    def two_sides(left, right):
        p = para(f"{left}\t{right}")
        p.paragraph_format.tab_stops.add_tab_stop(TEXT_WIDTH, WD_TAB_ALIGNMENT.RIGHT)

    for _ in range(5):  # letterhead space
        para()
    two_sides(parts["ref"], parts["date"])
    para()
    for line in parts["to"]:
        para(line)
    para()
    para("Dear Sir,")
    para()
    for line in parts["intro"]:
        para(line)
    para()
    para(parts["lead"])
    para()

    rows = [(text, amount) for amount, text in parts["items"]]
    rows.append((parts["total_words"], parts["total"]))
    table = doc.add_table(rows=len(rows), cols=2)
    table.style = "Table Grid"
    table.autofit = False
    for row, (text, amount) in zip(table.rows, rows):
        for cell, value, width in zip(row.cells, (text, amount), (TEXT_WIDTH - Cm(3.5), Cm(3.5))):
            cell.width = width
            cell.text = value
        row.cells[1].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT

    para()
    for line in parts["pay"]:
        para(line)
    para()
    for line in parts["account"]:
        para(line)
    para()
    two_sides("Thanks,", "Yours,")

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
