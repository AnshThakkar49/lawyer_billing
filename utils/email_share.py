"""Email button: hands the PDF to the device's mail app through the browser's share window."""
import base64
import json

from utils.bill_text import clean, file_name, money


def email_text(bill):
    number = f"{bill['bill_no']}/{bill['bill_year']}"
    client = " ".join(clean(bill["client_name"]).split())
    subject = f"Professional fee bill {number} - {client}"
    body = (
        "Dear Sir/Madam,\n\n"
        f"Please find attached professional fee bill {number} dated {bill['bill_date']:%d/%m/%Y} "
        f"for Rs.{money(bill['total'])}/- in the matter of {client}.\n\n"
        "Kindly arrange the payment to the account mentioned in the bill.\n\n"
        "Thanks and regards"
    )
    return subject, body


def email_button_html(bill, pdf: bytes) -> str:
    subject, body = email_text(bill)
    data = json.dumps({
        "pdf": base64.b64encode(pdf).decode(), "name": file_name(bill, "pdf"),
        "to": bill.get("email") or "", "subject": subject, "body": body,
    }).replace("<", "\\u003c")  # keep typed text from closing the script tag
    return """<!doctype html><html><head><style>
      body { margin: 0; font: 13px sans-serif; color: #808495; text-align: center; }
      button { width: 100%; height: 40px; border: 1px solid #c9c9d1; border-radius: 8px;
               background: #fff; color: #262730; font: 16px sans-serif; cursor: pointer; }
      p { margin: 6px 0 0; }
    </style></head><body>
    <button id="send">&#9993; Email</button><p id="note"></p>
    <script>
    const d = __DATA__;
    const note = document.getElementById("note");
    const bytes = Uint8Array.from(atob(d.pdf), c => c.charCodeAt(0));
    const file = new File([bytes], d.name, { type: "application/pdf" });

    function fallback() {
      const save = document.createElement("a");
      save.href = URL.createObjectURL(file);
      save.download = d.name;
      save.click();
      const mail = document.createElement("a");
      mail.href = "mailto:" + encodeURIComponent(d.to).replace("%40", "@") +
        "?subject=" + encodeURIComponent(d.subject) + "&body=" + encodeURIComponent(d.body);
      mail.target = "_blank";
      mail.click();
      note.textContent = "This browser cannot attach it for you. The PDF was downloaded: drag it into the email.";
    }

    document.getElementById("send").onclick = async () => {
      if (!(navigator.canShare && navigator.canShare({ files: [file] }))) return fallback();
      if (d.to) {
        navigator.clipboard?.writeText(d.to).catch(() => {});
        note.textContent = "Bank email copied. Paste it into the To box.";
      }
      try {
        await navigator.share({ files: [file], title: d.subject, text: d.body });
      } catch (error) {
        if (error.name !== "AbortError") fallback();
      }
    };
    </script></body></html>""".replace("__DATA__", data)
