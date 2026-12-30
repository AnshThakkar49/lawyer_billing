import csv
import hmac
import io
import os
from datetime import date
from decimal import Decimal

import streamlit as st

st.set_page_config(page_title="Lawyer Billing", page_icon="⚖️", layout="centered")


def secret(name):
    try:
        return str(st.secrets.get(name, ""))
    except FileNotFoundError:  # no secrets file at all
        return ""


# ── Login ────────────────────────────────────────────────────────────────────

if not st.session_state.get("logged_in"):
    st.title("⚖️ Lawyer Billing")
    expected = secret("APP_PASSWORD")
    if not expected:
        st.error("Set APP_PASSWORD in .streamlit/secrets.toml, then reload this page.")
        st.stop()
    with st.form("login"):
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Login", width="stretch"):
            if hmac.compare_digest(password.encode(), expected.encode()):
                st.session_state.logged_in = True
                st.rerun()
            st.error("Incorrect password.")
    st.stop()

if secret("DATABASE_URL"):  # hosted deployments keep it in secrets
    os.environ.setdefault("DATABASE_URL", secret("DATABASE_URL"))

from utils import db
from utils.amount_words import amount_to_words
from utils.bill_text import file_name, money
from utils.pdf_generator import generate_pdf
from utils.preview import pdf_pages, print_button_html
from utils.word_generator import generate_word

ACCOUNT_TYPES = ["S/B", "Current", "OD", "CC"]
SUBJECTS = ["Genuineness Certificate", "Search Report", "Legal Opinion", "Valuation Report", "Other"]
RCM_NOTE = ("GST on legal services by an advocate is payable by the recipient under reverse charge "
            "(Notification No. 13/2017-Central Tax (Rate)).")
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

state = st.session_state
state.setdefault("view", "dashboard")
state.setdefault("form_id", 0)


def go(view, **values):
    state.view = view
    state.update(values)


def new_bill():
    # A new form_id gives every widget a new key, so the form starts empty.
    state.form_id += 1
    state.rows = [0]
    go("new")


def bank_label(b):
    return f"{b['bank_name']}, {b['branch']} · A/c {b['account_number']}"


def bank_inputs(key, bank=None):
    bank = bank or {}
    left, right = st.columns(2)
    values = {
        "bank_name": left.text_input("Bank name", bank.get("bank_name", ""), key=f"{key}_name", max_chars=100),
        "branch": right.text_input("Branch", bank.get("branch", ""), key=f"{key}_branch", max_chars=100),
        "taluka": left.text_input("Taluka", bank.get("taluka", ""), key=f"{key}_taluka", max_chars=60),
        "district": right.text_input("District", bank.get("district", ""), key=f"{key}_district", max_chars=60),
        "account_number": left.text_input("Your account number", bank.get("account_number", ""), key=f"{key}_acc", max_chars=34),
        "account_type": right.selectbox(
            "Account type", ACCOUNT_TYPES, key=f"{key}_type",
            index=ACCOUNT_TYPES.index(bank["account_type"]) if bank.get("account_type") in ACCOUNT_TYPES else 0),
        "ifsc": left.text_input("IFSC (optional)", bank.get("ifsc", ""), key=f"{key}_ifsc", max_chars=11),
    }
    return {k: v.strip() for k, v in values.items()}


def bank_complete(bank):
    return all(bank[f] for f in ("bank_name", "branch", "account_number"))


def my_details():
    profile = db.get_profile()
    fields = [("name", "Name", 100), ("qualification", "Qualification", 100), ("address", "Office address", 250),
              ("phone", "Mobile", 40), ("email", "Email", 100), ("enrolment", "Bar Council enrolment no.", 40),
              ("pan", "PAN", 10), ("gstin", "GSTIN (only if registered)", 15)]
    with st.expander("My details (letterhead)", expanded=not profile.get("name")):
        with st.form("profile"):
            values = {k: st.text_input(label, profile.get(k, ""), max_chars=n).strip() for k, label, n in fields}
            values["tax_note"] = st.text_area(
                "Tax note printed on the bill (leave empty for none)",
                profile.get("tax_note", RCM_NOTE), max_chars=300).strip()
            if st.form_submit_button("Save my details", type="primary"):
                if values["name"]:
                    db.save_profile(values)
                    st.rerun()
                st.error("Name is required.")


def csv_cell(value):
    text = str(value)
    # Stop spreadsheet programs from running a cell as a formula.
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


def bills_csv():
    out = io.StringIO()
    writer = csv.writer(out)
    columns = ["bill_no", "bill_year", "bill_date", *db.BANK_FIELDS,
               "subject", "client_name", "property_details", "total"]
    writer.writerow(columns + ["items"])
    for bill in db.search_bills(limit=None):
        items = "; ".join(f"{i['description']} = {money(i['amount'])}" for i in bill["items"])
        writer.writerow([csv_cell(bill[c]) for c in columns] + [csv_cell(items)])
    return out.getvalue().encode("utf-8-sig")


# ── Dashboard ────────────────────────────────────────────────────────────────

def dashboard():
    st.title("⚖️ Lawyer Billing")
    st.button("➕ Generate Bill", type="primary", width="stretch", on_click=new_bill)

    my_details()

    st.subheader("Banks")
    banks = db.list_banks()
    if not banks:
        st.info("No banks yet. Add your first one below.")
    for bank in banks:
        with st.expander(bank_label(bank)):
            values = bank_inputs(f"bank{bank['id']}", bank)
            save, remove = st.columns(2)
            if save.button("Save changes", key=f"save{bank['id']}", width="stretch"):
                if bank_complete(values):
                    db.update_bank(bank["id"], values)
                    st.rerun()
                st.error("Bank name, branch and account number are required.")
            with remove.popover("Remove bank", width="stretch"):
                st.write("Saved bills stay as they are.")
                if st.button("Yes, remove", key=f"remove{bank['id']}"):
                    db.remove_bank(bank["id"])
                    st.rerun()

    with st.expander("Add a bank"):
        key = f"add{state.get('add_id', 0)}"
        values = bank_inputs(key)
        if st.button("Add bank", key=f"{key}_go", type="primary"):
            if bank_complete(values):
                db.add_bank(values)
                state.add_id = state.get("add_id", 0) + 1
                st.rerun()
            st.error("Bank name, branch and account number are required.")

    st.subheader("Saved bills")
    text = st.text_input("Search by bill number, client or bank", key="search")
    bills = db.search_bills(text)
    if not bills:
        st.info("No matching bills." if text else "No bills yet.")
        return
    for bill in bills:
        info, button = st.columns([5, 1])
        info.text(f"{bill['bill_no']}/{bill['bill_year']} · {bill['bill_date']:%d/%m/%Y} · "
                  f"{bill['client_name']} · {bill['bank_name']} · ₹{money(bill['total'])}")
        button.button("Open", key=f"open{bill['id']}", width="stretch",
                      on_click=go, args=("preview",), kwargs={"bill_id": bill["id"]})
    if len(bills) == 100:
        st.caption("Showing the latest 100. Search to find older bills.")
    st.download_button("Download all bills (backup)", data=bills_csv, on_click="ignore",
                       file_name=f"bills_backup_{date.today()}.csv", mime="text/csv")


# ── New bill ─────────────────────────────────────────────────────────────────

def add_row():
    state.rows.append(max(state.rows) + 1)


def remove_row(row):
    state.rows.remove(row)


def bill_form():
    st.button("← Dashboard", on_click=go, args=("dashboard",))
    st.title("New bill")
    banks = db.list_banks()
    if not banks:
        st.warning("Add a bank on the dashboard first.")
        return
    k = f"f{state.form_id}"
    by_id = {b["id"]: b for b in banks}

    bank_id = st.selectbox("Bank", list(by_id), index=None, placeholder="Choose the bank",
                           format_func=lambda i: bank_label(by_id[i]), key=f"{k}_bank")
    bank = by_id.get(bank_id)
    if bank:
        place = " ".join(p for p in (bank["branch"], bank["taluka"] and f"Ta. {bank['taluka']}",
                                     bank["district"] and f"Di. {bank['district']}") if p)
        st.text(f"To: The Branch Manager, {bank['bank_name']}, {place}\n"
                f"Pay into: {bank['account_type']} A/c {bank['account_number']}  {bank['ifsc']}")

    left, middle, right = st.columns(3)
    bill_date = left.date_input("Date", date.today(), format="DD/MM/YYYY", key=f"{k}_date")
    year = bill_date.year
    bill_no = right.number_input("Bill no.", min_value=1, step=1, value=None,
                                 placeholder=f"Auto ({db.next_bill_no(year)})", key=f"{k}_no")
    middle.text_input("Year", str(year), disabled=True, key=f"{k}_year{year}")

    subject = st.selectbox("Certificate type", SUBJECTS, key=f"{k}_subject")
    if subject == "Other":
        subject = st.text_input("Subject", key=f"{k}_custom", max_chars=150)
    client = st.text_input("Client name", key=f"{k}_client", max_chars=200)
    prop = st.text_area("Property details", key=f"{k}_property", max_chars=1000)

    st.subheader("Items")
    items = []
    for row in state.rows:
        d, a, x = st.columns([6, 3, 1], vertical_alignment="bottom")
        description = d.text_input("Description", key=f"{k}_d{row}", max_chars=500)
        amount = a.number_input("Amount (₹)", min_value=0.0, max_value=99_999_999.0,
                                value=None, step=50.0, format="%.2f", key=f"{k}_a{row}")
        x.button("✕", key=f"{k}_x{row}", help="Remove row", disabled=len(state.rows) == 1,
                 on_click=remove_row, args=(row,))
        items.append((description.strip(), Decimal(f"{amount or 0:.2f}")))
    st.button("+ Add item", on_click=add_row)

    total = sum((amount for _, amount in items), Decimal(0))
    st.metric("Total", f"₹ {total:,.2f}")
    if total:
        st.caption(amount_to_words(total))

    if not st.button("Generate bill", type="primary", width="stretch"):
        return
    filled = [(d, a) for d, a in items if d or a]
    if not bank or not client.strip() or not subject.strip():
        st.error("Choose a bank and fill in the client name and subject.")
    elif not filled or any(not d or not a for d, a in filled):
        st.error("Every item needs both a description and an amount.")
    elif total >= Decimal("10000000000"):
        st.error("The total is too large.")
    else:
        bill = {
            **{f: bank[f] for f in db.BANK_FIELDS},
            "bill_year": year, "bill_date": bill_date,
            "subject": subject.strip(), "client_name": client.strip(), "property_details": prop.strip(),
            "items": [{"description": d, "amount": float(a)} for d, a in filled],
            "total": total,
            "issuer": db.get_profile(),
        }
        saved_id = None
        # With no number typed, retry if another screen took the next number first.
        for _ in range(3):
            bill["bill_no"] = bill_no or db.next_bill_no(year)
            try:
                saved_id = db.save_bill(bill)
                break
            except db.DuplicateBillNumber:
                if bill_no:
                    break
        if saved_id is None:
            st.error(f"Bill {bill['bill_no']}/{year} already exists. Change the bill number.")
            return
        go("preview", bill_id=saved_id)
        st.rerun()


# ── Preview ──────────────────────────────────────────────────────────────────

def preview():
    left, right = st.columns(2)
    left.button("← Dashboard", on_click=go, args=("dashboard",), width="stretch")
    right.button("➕ New bill", on_click=new_bill, width="stretch")
    bill = db.get_bill(state.bill_id)
    if not bill:
        st.error("That bill was not found.")
        return
    st.title(f"Bill {bill['bill_no']}/{bill['bill_year']}")
    st.caption("Saved.")

    if not bill["issuer"]:  # saved before your details were entered
        bill["issuer"] = db.get_profile()
    pdf = generate_pdf(bill)
    pages = pdf_pages(pdf)
    word_col, pdf_col, print_col = st.columns(3)
    word_col.download_button("⬇ Download Word", generate_word(bill), file_name(bill, "docx"),
                             DOCX_MIME, on_click="ignore", width="stretch")
    pdf_col.download_button("⬇ Download PDF", pdf, file_name(bill, "pdf"),
                            "application/pdf", on_click="ignore", width="stretch")
    with print_col:
        st.iframe(print_button_html(pages), height=44)
    for page in pages:
        with st.container(border=True):
            st.image(page, width="stretch")


if st.sidebar.button("Logout"):
    state.logged_in = False
    state.view = "dashboard"
    st.rerun()

{"dashboard": dashboard, "new": bill_form, "preview": preview}[state.view]()
