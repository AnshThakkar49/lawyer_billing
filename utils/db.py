import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

BANK_FIELDS = ["bank_name", "branch", "taluka", "district",
               "account_type", "account_number", "ifsc", "email"]
BILL_FIELDS = ["bill_no", "bill_year", "bill_date", *BANK_FIELDS,
               "subject", "client_name", "property_details", "items", "total"]


class DuplicateBillNumber(Exception):
    pass


def _connect():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set. Add it to .env or the app secrets.")
    # One short-lived connection per action, so Neon can sleep when idle.
    return psycopg.connect(url, row_factory=dict_row, connect_timeout=15)


def _query(sql, params=()):
    with _connect() as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall() if cur.description else []


def init_schema():
    with _connect() as conn:
        conn.execute((ROOT / "schema.sql").read_text(encoding="utf-8"))


def list_banks():
    return _query("SELECT * FROM banks WHERE active ORDER BY bank_name, branch, id")


def add_bank(bank):
    cols = ", ".join(BANK_FIELDS)
    marks = ", ".join(["%s"] * len(BANK_FIELDS))
    _query(f"INSERT INTO banks ({cols}) VALUES ({marks})", [bank[f] for f in BANK_FIELDS])


def update_bank(bank_id, bank):
    sets = ", ".join(f"{f} = %s" for f in BANK_FIELDS)
    _query(f"UPDATE banks SET {sets} WHERE id = %s", [*(bank[f] for f in BANK_FIELDS), bank_id])


def remove_bank(bank_id):
    _query("UPDATE banks SET active = FALSE WHERE id = %s", [bank_id])


def get_letterhead():
    rows = _query("SELECT image FROM letterhead WHERE id = 1")
    return bytes(rows[0]["image"]) if rows else None


def save_letterhead(png):
    _query("INSERT INTO letterhead (id, image) VALUES (1, %s) "
           "ON CONFLICT (id) DO UPDATE SET image = EXCLUDED.image", [png])


def next_bill_no(year):
    return _query("SELECT COALESCE(MAX(bill_no), 0) + 1 AS n FROM bills WHERE bill_year = %s", [year])[0]["n"]


def save_bill(bill):
    """Insert the bill and its items in one statement. Returns the new id."""
    values = [Jsonb(bill[f]) if f == "items" else bill[f] for f in BILL_FIELDS]
    cols = ", ".join(BILL_FIELDS)
    marks = ", ".join(["%s"] * len(BILL_FIELDS))
    try:
        return _query(f"INSERT INTO bills ({cols}) VALUES ({marks}) RETURNING id", values)[0]["id"]
    except psycopg.errors.UniqueViolation as e:
        raise DuplicateBillNumber from e


def get_bill(bill_id):
    rows = _query("SELECT * FROM bills WHERE id = %s", [bill_id])
    return rows[0] if rows else None


def search_bills(text="", limit=100):
    """Newest first. text matches number/year, client or bank. limit=None returns all."""
    pattern = "%" + text.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    return _query(
        "SELECT * FROM bills WHERE (bill_no || '/' || bill_year) ILIKE %s "
        "OR client_name ILIKE %s OR bank_name ILIKE %s OR branch ILIKE %s "
        "ORDER BY bill_year DESC, bill_no DESC LIMIT %s",
        [pattern] * 4 + [limit],
    )
