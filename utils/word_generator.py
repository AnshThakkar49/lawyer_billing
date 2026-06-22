import io
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def _set_font(run, size_pt=10):
    run.font.name = "Century Gothic"
    run.font.size = Pt(size_pt)
    r = run._r
    rPr = r.get_or_add_rPr()
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Century Gothic")
    rFonts.set(qn("w:hAnsi"), "Century Gothic")
    rPr.insert(0, rFonts)


def _para_font(para, size_pt=10):
    pPr = para._p.get_or_add_pPr()
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Century Gothic")
    rFonts.set(qn("w:hAnsi"), "Century Gothic")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(size_pt * 2)))
    szCs = OxmlElement("w:szCs")
    szCs.set(qn("w:val"), str(int(size_pt * 2)))
    rPr.append(rFonts)
    rPr.append(sz)
    rPr.append(szCs)
    pPr.append(rPr)


def _add_para(doc, text, align=WD_ALIGN_PARAGRAPH.LEFT, bold=False, size_pt=10) -> None:
    p = doc.add_paragraph()
    p.alignment = align
    _para_font(p, size_pt)
    run = p.add_run(text)
    run.bold = bold
    _set_font(run, size_pt)


def _add_cell_para(cell, text, align=WD_ALIGN_PARAGRAPH.LEFT, size_pt=10):
    p = cell.add_paragraph()
    p.alignment = align
    _para_font(p, size_pt)
    run = p.add_run(text)
    _set_font(run, size_pt)
    return p


def _remove_border(table):
    """Remove the outer table border but keep cell borders (TableGrid default)."""
    pass  # Keep TableGrid style — matches original


def _set_col_widths(table, widths_cm):
    for row in table.rows:
        for i, cell in enumerate(row.cells):
            tc = cell._tc
            tcPr = tc.get_or_add_tcPr()
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:w"), str(int(widths_cm[i] * 567)))  # 567 twips per cm
            tcW.set(qn("w:type"), "dxa")
            tcPr.append(tcW)


def generate_word(bill_no, bill_year, bill_date, recipient_bank, branch,
                  taluka, district, subject, client_name, property_details,
                  items, account, amount_in_words) -> bytes:
    """
    items: list of {"description": str, "amount": float}
    account: dict with keys account_type, account_number
    """
    doc = Document()

    # Shrink default margins
    for section in doc.sections:
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(3)
        section.right_margin = Cm(2.5)

    total = sum(item["amount"] for item in items)

    # --- Blank lines at top (letterhead space) ---
    for _ in range(4):
        _add_para(doc, "")

    # --- Bill No + Date on same line ---
    p = doc.add_paragraph()
    _para_font(p, 10)
    run_no = p.add_run(f"Ref.Pro.Bill No.{bill_no}/{bill_year}")
    _set_font(run_no, 10)
    # Pad with spaces to push date to the right
    run_space = p.add_run("\t\t\t\t\t\t\t")
    _set_font(run_space, 10)
    run_date = p.add_run(f"Date.{bill_date}")
    _set_font(run_date, 10)

    _add_para(doc, "To,")
    _add_para(doc, "The Branch Manager,")
    _add_para(doc, f"{recipient_bank},")

    branch_line = branch
    if taluka:
        branch_line += f" Ta. {taluka}"
    if district:
        branch_line += f" Di. {district}"
    _add_para(doc, branch_line)
    _add_para(doc, "")
    _add_para(doc, "Dear Sir,")
    _add_para(doc, "")
    _add_para(doc, f"Here With Bill for {subject}  of….")
    _add_para(doc, f"{client_name}  Property Located : {property_details},")
    _add_para(doc, "")
    _add_para(doc, "The Advocate fees and other Expenses of said Matter are as Under….")
    _add_para(doc, "")

    # --- Items table ---
    # 2 rows x 2 cols:
    # Row 1: [all amounts stacked] | [all descriptions stacked]
    # Row 2: [total]               | [Total Rupees ... Only]
    table = doc.add_table(rows=2, cols=2)
    table.style = "Table Grid"

    _set_col_widths(table, [4.0, 11.0])

    amt_cell = table.cell(0, 0)
    desc_cell = table.cell(0, 1)
    # Clear default empty paragraph
    for cell in [amt_cell, desc_cell]:
        for p in cell.paragraphs:
            p.clear()

    for item in items:
        amt_text = f"   {int(item['amount']) if item['amount'] == int(item['amount']) else item['amount']}/-"
        _add_cell_para(amt_cell, amt_text, WD_ALIGN_PARAGRAPH.RIGHT)
        _add_cell_para(desc_cell, item["description"])

    # Total row
    total_amt_cell = table.cell(1, 0)
    total_desc_cell = table.cell(1, 1)
    for cell in [total_amt_cell, total_desc_cell]:
        for p in cell.paragraphs:
            p.clear()

    total_text = f"   {int(total) if total == int(total) else total}/-"
    _add_cell_para(total_amt_cell, total_text, WD_ALIGN_PARAGRAPH.RIGHT)
    _add_cell_para(total_desc_cell, f"Total Rupees {amount_in_words}")

    _add_para(doc, "")

    total_display = int(total) if total == int(total) else total
    _add_para(doc, f"Please Pay Rs.{total_display}/-")
    _add_para(doc, "Towards My Legal Fees & Expense.")
    _add_para(doc, "")
    _add_para(doc, "My Account Detail are as Under :-")

    acc_type = account.get("account_type", "S/B")
    acc_no = account.get("account_number", "")
    acc_line = f"{acc_type} A/c. No. {acc_no}"
    if account.get("bank_name"):
        acc_line += f"\n{account['bank_name']}"
    if account.get("ifsc"):
        acc_line += f"\nIFSC: {account['ifsc']}"
    _add_para(doc, acc_line)
    _add_para(doc, "")

    # Sign-off: Thanks + Yours on same line
    p = doc.add_paragraph()
    _para_font(p, 10)
    run_t = p.add_run("Thanks,")
    _set_font(run_t, 10)
    run_sp = p.add_run("\t\t\t\t\t\t\t")
    _set_font(run_sp, 10)
    run_y = p.add_run("Yours,")
    _set_font(run_y, 10)

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.read()
