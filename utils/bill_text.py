"""Wording shared by the PDF and Word versions of a bill."""
import re
from decimal import Decimal

from utils.amount_words import amount_to_words

_XML_UNSAFE = re.compile(r"[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")


def clean(value) -> str:
    return _XML_UNSAFE.sub("", str(value or "")).strip()


def money(value) -> str:
    d = Decimal(str(value))
    return str(int(d)) if d == int(d) else f"{d:.2f}"


def bill_parts(bill) -> dict:
    branch_line = clean(bill["branch"])
    if bill.get("taluka"):
        branch_line += f" Ta. {clean(bill['taluka'])}"
    if bill.get("district"):
        branch_line += f" Di. {clean(bill['district'])}"

    client_line = clean(bill["client_name"])
    if clean(bill.get("property_details")):
        client_line += f"  Property Located : {clean(bill['property_details'])},"

    me = {k: clean(v) for k, v in (bill.get("issuer") or {}).items()}
    contact = "   |   ".join(p for p in (me.get("phone") and f"Mobile: {me['phone']}",
                                        me.get("email") and f"Email: {me['email']}") if p)
    head = [p for p in (me.get("qualification"), me.get("address"), contact,
                        me.get("enrolment") and f"Enrolment No. {me['enrolment']}") if p]

    account = [f"Account Holder: {me['name']}"] if me.get("name") else []
    account += [f"{clean(bill['account_type'])} A/c. No. {clean(bill['account_number'])}",
                f"{clean(bill['bank_name'])}, {clean(bill['branch'])}"]
    if bill.get("ifsc"):
        account.append(f"IFSC: {clean(bill['ifsc'])}")
    if me.get("pan"):
        account.append(f"PAN: {me['pan']}")
    if me.get("gstin"):
        account.append(f"GSTIN: {me['gstin']}")

    return {
        "name": me.get("name", ""),
        "head": head,
        "title": "PROFESSIONAL FEE BILL",
        "columns": ("Particulars", "Amount (Rs.)"),
        "tax_note": me.get("tax_note", ""),
        "footer": "This is a computer-generated bill and does not require a signature.",
        "ref": f"Ref.Pro.Bill No.{bill['bill_no']}/{bill['bill_year']}",
        "date": f"Date.{bill['bill_date']:%d/%m/%Y}",
        "to": ["To,", "The Branch Manager,", f"{clean(bill['bank_name'])},", branch_line],
        "intro": [f"Here With Bill for {clean(bill['subject'])}  of….", client_line],
        "lead": "The Advocate fees and other Expenses of said Matter are as Under….",
        "items": [(f"{money(i['amount'])}/-", clean(i["description"])) for i in bill["items"]],
        "total": f"{money(bill['total'])}/-",
        "total_words": f"Total Rupees {amount_to_words(bill['total'])}",
        "pay": [f"Please Pay Rs.{money(bill['total'])}/-", "Towards My Legal Fees & Expense."],
        "account": ["My Account Detail are as Under :-", *account],
    }


def file_name(bill, ext) -> str:
    client = re.sub(r"[^\w-]+", "_", bill["client_name"]).strip("_")[:40]
    return f"Bill_{bill['bill_no']}_{bill['bill_year']}_{client}.{ext}"
