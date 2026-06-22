import io
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER


def _style(name, **kwargs):
    defaults = dict(fontName="Helvetica", fontSize=10, leading=14)
    defaults.update(kwargs)
    return ParagraphStyle(name, **defaults)


def generate_pdf(bill_no, bill_year, bill_date, recipient_bank, branch,
                 taluka, district, subject, client_name, property_details,
                 items, account, amount_in_words) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        leftMargin=3 * cm,
        rightMargin=2.5 * cm,
    )

    normal = _style("normal")
    right = _style("right", alignment=TA_RIGHT)
    bold = _style("bold", fontName="Helvetica-Bold")

    W = A4[0] - 5.5 * cm  # usable width

    story = []

    # Spacer for letterhead
    story.append(Spacer(1, 3 * cm))

    # Bill No + Date
    header_data = [
        [
            Paragraph(f"Ref.Pro.Bill No.{bill_no}/{bill_year}", normal),
            Paragraph(f"Date.{bill_date}", right),
        ]
    ]
    header_table = Table(header_data, colWidths=[W * 0.6, W * 0.4])
    header_table.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0),
                                      ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                      ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    story.append(header_table)
    story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("To,", normal))
    story.append(Paragraph("The Branch Manager,", normal))
    story.append(Paragraph(f"{recipient_bank},", normal))

    branch_line = branch
    if taluka:
        branch_line += f" Ta. {taluka}"
    if district:
        branch_line += f" Di. {district}"
    story.append(Paragraph(branch_line, normal))
    story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("Dear Sir,", normal))
    story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph(f"Here With Bill for {subject}  of….", normal))
    story.append(Paragraph(f"{client_name}  Property Located : {property_details},", normal))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("The Advocate fees and other Expenses of said Matter are as Under….", normal))
    story.append(Spacer(1, 0.3 * cm))

    total = sum(item["amount"] for item in items)

    # Items table — amounts left col, descriptions right col
    # Row 1: all amounts stacked | all descriptions stacked
    amt_paras = [
        Paragraph(f"{int(item['amount']) if item['amount'] == int(item['amount']) else item['amount']}/-", right)
        for item in items
    ]
    desc_paras = [Paragraph(item["description"], normal) for item in items]

    # Combine into single-cell content using nested table trick
    amt_inner = Table([[p] for p in amt_paras], colWidths=[3.5 * cm])
    amt_inner.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0),
                                   ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                   ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    desc_inner = Table([[p] for p in desc_paras], colWidths=[W - 3.5 * cm])
    desc_inner.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 4),
                                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))

    total_display = int(total) if total == int(total) else total

    items_table_data = [
        [amt_inner, desc_inner],
        [
            Paragraph(f"{total_display}/-", right),
            Paragraph(f"Total Rupees {amount_in_words}", normal),
        ],
    ]
    items_table = Table(items_table_data, colWidths=[3.5 * cm, W - 3.5 * cm])
    items_table.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.5, colors.black),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(items_table)
    story.append(Spacer(1, 0.4 * cm))

    story.append(Paragraph(f"Please Pay Rs.{total_display}/-", normal))
    story.append(Paragraph("Towards My Legal Fees &amp; Expense.", normal))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("My Account Detail are as Under :-", normal))

    acc_type = account.get("account_type", "S/B")
    acc_no = account.get("account_number", "")
    story.append(Paragraph(f"{acc_type} A/c. No. {acc_no}", normal))
    if account.get("bank_name"):
        story.append(Paragraph(account["bank_name"], normal))
    if account.get("ifsc"):
        story.append(Paragraph(f"IFSC: {account['ifsc']}", normal))

    story.append(Spacer(1, 0.5 * cm))

    signoff_data = [[Paragraph("Thanks,", normal), Paragraph("Yours,", right)]]
    signoff_table = Table(signoff_data, colWidths=[W * 0.5, W * 0.5])
    signoff_table.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0),
                                       ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    story.append(signoff_table)

    doc.build(story)
    buf.seek(0)
    return buf.read()
