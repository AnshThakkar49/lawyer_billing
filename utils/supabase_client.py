import streamlit as st
from supabase import create_client, Client

_client: Client | None = None


def get_supabase() -> Client:
    global _client
    if _client is None:
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_KEY"]
        _client = create_client(url, key)
    return _client


def get_next_bill_no(year: int) -> int:
    sb = get_supabase()
    result = sb.table("bills").select("bill_no").eq("bill_year", year).order("bill_no", desc=True).limit(1).execute()
    if result.data:
        return result.data[0]["bill_no"] + 1
    return 1


def get_accounts():
    sb = get_supabase()
    return sb.table("payee_accounts").select("*").eq("is_active", True).order("is_default", desc=True).execute().data


def save_bill(bill: dict, items: list[dict]) -> str:
    sb = get_supabase()
    bill_result = sb.table("bills").insert(bill).execute()
    bill_id = bill_result.data[0]["id"]
    for i, item in enumerate(items):
        item["bill_id"] = bill_id
        item["sort_order"] = i
    sb.table("bill_items").insert(items).execute()
    return bill_id


def get_bills(limit: int = 50):
    sb = get_supabase()
    return (
        sb.table("bills")
        .select("*, payee_accounts(label, account_type, account_number)")
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
        .data
    )


def get_bill_items(bill_id: str):
    sb = get_supabase()
    return (
        sb.table("bill_items")
        .select("*")
        .eq("bill_id", bill_id)
        .order("sort_order")
        .execute()
        .data
    )


def save_account(account: dict):
    sb = get_supabase()
    if account.get("is_default"):
        sb.table("payee_accounts").update({"is_default": False}).eq("is_default", True).execute()
    sb.table("payee_accounts").insert(account).execute()


def update_account(account_id: str, account: dict):
    sb = get_supabase()
    if account.get("is_default"):
        sb.table("payee_accounts").update({"is_default": False}).eq("is_default", True).execute()
    sb.table("payee_accounts").update(account).eq("id", account_id).execute()


def delete_account(account_id: str):
    sb = get_supabase()
    sb.table("payee_accounts").update({"is_active": False}).eq("id", account_id).execute()
