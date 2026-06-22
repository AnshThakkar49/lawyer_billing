import streamlit as st
from datetime import date, datetime

st.set_page_config(page_title="Lawyer Billing", page_icon="⚖️", layout="wide")

# ── Auth ─────────────────────────────────────────────────────────────────────

def check_login():
    if st.session_state.get("logged_in"):
        return True
    st.title("⚖️ Lawyer Billing")
    st.subheader("Login")
    pwd = st.text_input("Password", type="password")
    if st.button("Login", use_container_width=True):
        if pwd == st.secrets.get("APP_PASSWORD", ""):
            st.session_state.logged_in = True
            st.rerun()
        else:
            st.error("Incorrect password.")
    return False


if not check_login():
    st.stop()

# ── Imports (after auth so secrets are loaded) ───────────────────────────────

from utils.supabase_client import (
    get_next_bill_no, get_accounts, save_bill, get_bills,
    get_bill_items, save_account, update_account, delete_account,
)
from utils.word_generator import generate_word
from utils.pdf_generator import generate_pdf
from utils.amount_words import amount_to_words

# ── Sidebar nav ──────────────────────────────────────────────────────────────

st.sidebar.title("⚖️ Lawyer Billing")
page = st.sidebar.radio(
    "Menu",
    ["Create Bill", "Bill History", "Manage Accounts"],
    label_visibility="collapsed",
)
if st.sidebar.button("Logout"):
    st.session_state.logged_in = False
    st.rerun()

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: Create Bill
# ═══════════════════════════════════════════════════════════════════════════════

if page == "Create Bill":
    st.title("Create New Bill")

    today = date.today()
    current_year = today.year

    # Init session state for line items
    if "items" not in st.session_state:
        st.session_state.items = [{"description": "", "amount": 0.0}]

    col1, col2 = st.columns(2)
    with col1:
        bill_no = st.number_input(
            "Bill No",
            min_value=1,
            value=get_next_bill_no(current_year),
            step=1,
        )
        bill_year = st.number_input("Bill Year", min_value=2000, max_value=2100, value=current_year, step=1)
    with col2:
        bill_date = st.date_input("Bill Date", value=today)

    st.divider()
    st.subheader("Recipient (Bank being billed)")

    col1, col2 = st.columns(2)
    with col1:
        recipient_bank = st.text_input("Bank Name", placeholder="Central Bank of India")
        branch = st.text_input("Branch", placeholder="Umata Branch")
    with col2:
        taluka = st.text_input("Taluka", placeholder="Visnagar")
        district = st.text_input("District", placeholder="Mehsana")

    st.divider()
    st.subheader("Certificate / Subject")

    SUBJECTS = [
        "Genuineness Certificate",
        "Search Report",
        "Legal Opinion",
        "Valuation Report",
        "Other",
    ]
    subject_choice = st.selectbox("Certificate Type", SUBJECTS)
    if subject_choice == "Other":
        subject = st.text_input("Custom subject")
    else:
        subject = subject_choice

    st.divider()
    st.subheader("Client Details")

    client_name = st.text_input("Client Name", placeholder="Jigneshaben Alpeshbharthi Goswami")
    property_details = st.text_area(
        "Property Details",
        placeholder="R.S.No.2789 Plot No.30 of Village Visnagar Ta. Visnagar Di.Mehsana",
        height=80,
    )

    st.divider()
    st.subheader("Bill Items")

    to_remove = None
    for i, item in enumerate(st.session_state.items):
        c1, c2, c3 = st.columns([5, 2, 1])
        with c1:
            st.session_state.items[i]["description"] = st.text_input(
                "Description", value=item["description"], key=f"desc_{i}",
                placeholder="Certified Copy of Sale Deed No.2226/2024"
            )
        with c2:
            st.session_state.items[i]["amount"] = st.number_input(
                "Amount (₹)", value=float(item["amount"]), min_value=0.0,
                step=50.0, key=f"amt_{i}"
            )
        with c3:
            st.write("")
            st.write("")
            if st.button("✕", key=f"del_{i}", help="Remove row") and len(st.session_state.items) > 1:
                to_remove = i

    if to_remove is not None:
        st.session_state.items.pop(to_remove)
        st.rerun()

    if st.button("+ Add Item"):
        st.session_state.items.append({"description": "", "amount": 0.0})
        st.rerun()

    total = sum(item["amount"] for item in st.session_state.items)
    words = amount_to_words(total) if total > 0 else ""

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Amount", f"₹ {total:,.2f}")
    with col2:
        st.info(f"**In Words:** {words}")

    st.divider()
    st.subheader("Payment Account (Your Account)")

    accounts = get_accounts()
    if not accounts:
        st.warning("No payee accounts saved. Add one in **Manage Accounts**.")
        st.stop()

    account_labels = [
        f"{a['label']} — {a['account_type']} {a['account_number']}" for a in accounts
    ]
    default_idx = next((i for i, a in enumerate(accounts) if a.get("is_default")), 0)
    selected_idx = st.selectbox("Select Account", range(len(account_labels)),
                                format_func=lambda i: account_labels[i],
                                index=default_idx)
    selected_account = accounts[selected_idx]

    st.divider()

    col1, col2, col3 = st.columns(3)
    with col1:
        generate = st.button("Generate & Save", type="primary", use_container_width=True)
    with col2:
        word_ph = st.empty()
    with col3:
        pdf_ph = st.empty()

    if generate:
        if not recipient_bank or not branch or not client_name or not subject:
            st.error("Please fill in Bank Name, Branch, Client Name and Subject.")
        elif total == 0:
            st.error("Add at least one item with an amount.")
        else:
            bill_date_str = bill_date.strftime("%d/%m/%Y")
            words = amount_to_words(total)

            # Save to Supabase
            bill_record = {
                "bill_no": int(bill_no),
                "bill_year": int(bill_year),
                "bill_date": bill_date.isoformat(),
                "recipient_bank": recipient_bank,
                "branch": branch,
                "taluka": taluka,
                "district": district,
                "subject": subject,
                "client_name": client_name,
                "property_details": property_details,
                "payee_account_id": selected_account["id"],
                "total_amount": total,
                "amount_in_words": words,
            }
            items_to_save = [
                {"description": it["description"], "amount": it["amount"]}
                for it in st.session_state.items
                if it["description"].strip()
            ]

            try:
                bill_id = save_bill(bill_record, items_to_save)
                st.success(f"Bill #{bill_no}/{bill_year} saved!")
            except Exception as e:
                st.error(f"Failed to save: {e}")
                st.stop()

            # Generate Word
            word_bytes = generate_word(
                bill_no=int(bill_no), bill_year=int(bill_year),
                bill_date=bill_date_str,
                recipient_bank=recipient_bank, branch=branch,
                taluka=taluka, district=district,
                subject=subject, client_name=client_name,
                property_details=property_details,
                items=items_to_save,
                account=selected_account,
                amount_in_words=words,
            )
            word_ph.download_button(
                "⬇ Download Word",
                data=word_bytes,
                file_name=f"Bill_{bill_no}_{bill_year}_{client_name.split()[0]}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )

            # Generate PDF
            pdf_bytes = generate_pdf(
                bill_no=int(bill_no), bill_year=int(bill_year),
                bill_date=bill_date_str,
                recipient_bank=recipient_bank, branch=branch,
                taluka=taluka, district=district,
                subject=subject, client_name=client_name,
                property_details=property_details,
                items=items_to_save,
                account=selected_account,
                amount_in_words=words,
            )
            pdf_ph.download_button(
                "⬇ Download PDF",
                data=pdf_bytes,
                file_name=f"Bill_{bill_no}_{bill_year}_{client_name.split()[0]}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

            # Reset items for next bill
            st.session_state.items = [{"description": "", "amount": 0.0}]

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: Bill History
# ═══════════════════════════════════════════════════════════════════════════════

elif page == "Bill History":
    st.title("Bill History")

    bills = get_bills()
    if not bills:
        st.info("No bills yet. Create your first bill.")
    else:
        for bill in bills:
            acc = bill.get("payee_accounts") or {}
            acc_label = f"{acc.get('account_type','')} {acc.get('account_number','')}" if acc else "—"
            created = bill.get("created_at", "")[:10]
            with st.expander(
                f"Bill #{bill['bill_no']}/{bill['bill_year']}  |  {bill['client_name']}  |  {bill['recipient_bank']}  |  ₹{bill['total_amount']:,.0f}  |  {created}"
            ):
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Date:** {bill['bill_date']}")
                    st.write(f"**Bank:** {bill['recipient_bank']}, {bill['branch']}")
                    st.write(f"**Subject:** {bill['subject']}")
                with col2:
                    st.write(f"**Client:** {bill['client_name']}")
                    st.write(f"**Property:** {bill.get('property_details', '')}")
                    st.write(f"**Paid to:** {acc_label}")

                items = get_bill_items(bill["id"])
                if items:
                    st.write("**Items:**")
                    for it in items:
                        st.write(f"- {it['description']}  —  ₹{it['amount']:,.0f}")

                st.write(f"**Total:** ₹{bill['total_amount']:,.0f}  ({bill['amount_in_words']})")

                # Re-generate downloads
                bill_date_str = datetime.fromisoformat(bill["bill_date"]).strftime("%d/%m/%Y")
                items_data = [{"description": it["description"], "amount": it["amount"]} for it in items]
                account_data = acc if acc else {}

                dcol1, dcol2 = st.columns(2)
                with dcol1:
                    word_bytes = generate_word(
                        bill_no=bill["bill_no"], bill_year=bill["bill_year"],
                        bill_date=bill_date_str,
                        recipient_bank=bill["recipient_bank"], branch=bill["branch"],
                        taluka=bill.get("taluka", ""), district=bill.get("district", ""),
                        subject=bill["subject"], client_name=bill["client_name"],
                        property_details=bill.get("property_details", ""),
                        items=items_data, account=account_data,
                        amount_in_words=bill["amount_in_words"],
                    )
                    st.download_button(
                        "⬇ Word",
                        data=word_bytes,
                        file_name=f"Bill_{bill['bill_no']}_{bill['bill_year']}.docx",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        key=f"word_{bill['id']}",
                    )
                with dcol2:
                    pdf_bytes = generate_pdf(
                        bill_no=bill["bill_no"], bill_year=bill["bill_year"],
                        bill_date=bill_date_str,
                        recipient_bank=bill["recipient_bank"], branch=bill["branch"],
                        taluka=bill.get("taluka", ""), district=bill.get("district", ""),
                        subject=bill["subject"], client_name=bill["client_name"],
                        property_details=bill.get("property_details", ""),
                        items=items_data, account=account_data,
                        amount_in_words=bill["amount_in_words"],
                    )
                    st.download_button(
                        "⬇ PDF",
                        data=pdf_bytes,
                        file_name=f"Bill_{bill['bill_no']}_{bill['bill_year']}.pdf",
                        mime="application/pdf",
                        key=f"pdf_{bill['id']}",
                    )

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: Manage Accounts
# ═══════════════════════════════════════════════════════════════════════════════

elif page == "Manage Accounts":
    st.title("Manage Payee Accounts")
    st.caption("These are YOUR bank accounts that appear on the bill for clients to pay into.")

    accounts = get_accounts()

    if accounts:
        st.subheader("Existing Accounts")
        for acc in accounts:
            with st.expander(f"{acc['label']}  |  {acc['account_type']} {acc['account_number']}" + (" ★ Default" if acc.get("is_default") else "")):
                c1, c2 = st.columns(2)
                with c1:
                    new_label = st.text_input("Label", value=acc["label"], key=f"lbl_{acc['id']}")
                    new_type = st.selectbox("Account Type", ["S/B", "Current", "OD", "FD"],
                                            index=["S/B", "Current", "OD", "FD"].index(acc["account_type"])
                                            if acc["account_type"] in ["S/B", "Current", "OD", "FD"] else 0,
                                            key=f"typ_{acc['id']}")
                    new_no = st.text_input("Account Number", value=acc["account_number"], key=f"no_{acc['id']}")
                with c2:
                    new_bank = st.text_input("Bank Name (optional)", value=acc.get("bank_name") or "", key=f"bnk_{acc['id']}")
                    new_ifsc = st.text_input("IFSC (optional)", value=acc.get("ifsc") or "", key=f"ifc_{acc['id']}")
                    new_default = st.checkbox("Set as Default", value=acc.get("is_default", False), key=f"def_{acc['id']}")

                uc1, uc2 = st.columns(2)
                with uc1:
                    if st.button("Update", key=f"upd_{acc['id']}"):
                        update_account(acc["id"], {
                            "label": new_label, "account_type": new_type,
                            "account_number": new_no, "bank_name": new_bank or None,
                            "ifsc": new_ifsc or None, "is_default": new_default,
                        })
                        st.success("Updated!")
                        st.rerun()
                with uc2:
                    if st.button("Delete", key=f"dlt_{acc['id']}", type="secondary"):
                        delete_account(acc["id"])
                        st.rerun()

    st.divider()
    st.subheader("Add New Account")

    with st.form("add_account"):
        c1, c2 = st.columns(2)
        with c1:
            label = st.text_input("Label / Nickname", placeholder="e.g. SBI Savings")
            acc_type = st.selectbox("Account Type", ["S/B", "Current", "OD", "FD"])
            acc_no = st.text_input("Account Number")
        with c2:
            bank_name = st.text_input("Bank Name (optional)")
            ifsc = st.text_input("IFSC Code (optional)")
            is_default = st.checkbox("Set as Default Account")

        if st.form_submit_button("Add Account", type="primary"):
            if not label or not acc_no:
                st.error("Label and Account Number are required.")
            else:
                save_account({
                    "label": label, "account_type": acc_type,
                    "account_number": acc_no,
                    "bank_name": bank_name or None,
                    "ifsc": ifsc or None,
                    "is_default": is_default,
                    "is_active": True,
                })
                st.success("Account added!")
                st.rerun()
