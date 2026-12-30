"""A .eml file that Outlook opens as an unsent message with the bill attached."""
from email import policy
from email.message import EmailMessage

from utils.bill_text import clean, file_name, money


def email_draft(bill, pdf: bytes) -> bytes:
    number = f"{bill['bill_no']}/{bill['bill_year']}"
    client = " ".join(clean(bill["client_name"]).split())
    msg = EmailMessage(policy=policy.SMTP)
    msg["X-Unsent"] = "1"  # tells Outlook this is a draft to edit and send
    if bill.get("email"):
        msg["To"] = bill["email"]
    msg["Subject"] = f"Professional fee bill {number} - {client}"
    msg.set_content(
        "Dear Sir/Madam,\n\n"
        f"Please find attached professional fee bill {number} dated {bill['bill_date']:%d/%m/%Y} "
        f"for Rs.{money(bill['total'])}/- in the matter of {client}.\n\n"
        "Kindly arrange the payment to the account mentioned in the bill.\n\n"
        "Thanks and regards"
    )
    msg.add_attachment(pdf, maintype="application", subtype="pdf", filename=file_name(bill, "pdf"))
    return msg.as_bytes()
