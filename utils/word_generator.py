import io

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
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

    def centered(text, size=10, bold=False):
        p = para()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(text)
        run.bold = bold
        run.font.size = Pt(size)
        return p

    if parts["name"]:
        centered(parts["name"], 16, True)
        for line in parts["head"]:
            centered(line)
        border = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        for key, value in (("val", "single"), ("sz", "8"), ("space", "4"), ("color", "000000")):
            bottom.set(qn(f"w:{key}"), value)
        border.append(bottom)
        doc.paragraphs[-1]._p.get_or_add_pPr().insert(0, border)
    else:
        for _ in range(5):  # no details saved yet: leave room for a letterhead
            para()
    para()
    centered(parts["title"], 12, True)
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

    rows = [parts["columns"]] + [(text, amount) for amount, text in parts["items"]]
    rows.append((parts["total_words"], parts["total"]))
    table = doc.add_table(rows=len(rows), cols=2)
    table.style = "Table Grid"
    table.autofit = False
    for row, (text, amount) in zip(table.rows, rows):
        for cell, value, width in zip(row.cells, (text, amount), (TEXT_WIDTH - Cm(3.5), Cm(3.5))):
            cell.width = width
            cell.text = value
        row.cells[1].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for cell in table.rows[0].cells:
        cell.paragraphs[0].runs[0].bold = True

    para()
    for line in parts["pay"]:
        para(line)
    para()
    for line in parts["account"]:
        para(line)
    if parts["tax_note"]:
        para()
        para(parts["tax_note"])
    section.footer_distance = Cm(1)
    note = section.footer.paragraphs[0]
    note.text = parts["footer"]
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    note.runs[0].font.size = Pt(8)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
