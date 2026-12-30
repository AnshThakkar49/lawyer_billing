-- Applied by: python init_db.py
CREATE TABLE IF NOT EXISTS banks (
    id             SERIAL PRIMARY KEY,
    bank_name      TEXT NOT NULL,
    branch         TEXT NOT NULL,
    taluka         TEXT NOT NULL DEFAULT '',
    district       TEXT NOT NULL DEFAULT '',
    account_type   TEXT NOT NULL DEFAULT 'S/B',
    account_number TEXT NOT NULL,
    ifsc           TEXT NOT NULL DEFAULT '',
    active         BOOLEAN NOT NULL DEFAULT TRUE,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Each bill keeps its own copy of the bank details, so later edits never change it.
CREATE TABLE IF NOT EXISTS bills (
    id               SERIAL PRIMARY KEY,
    bill_no          INTEGER NOT NULL,
    bill_year        INTEGER NOT NULL,
    bill_date        DATE NOT NULL,
    bank_name        TEXT NOT NULL,
    branch           TEXT NOT NULL,
    taluka           TEXT NOT NULL DEFAULT '',
    district         TEXT NOT NULL DEFAULT '',
    account_type     TEXT NOT NULL,
    account_number   TEXT NOT NULL,
    ifsc             TEXT NOT NULL DEFAULT '',
    subject          TEXT NOT NULL,
    client_name      TEXT NOT NULL,
    property_details TEXT NOT NULL DEFAULT '',
    items            JSONB NOT NULL,
    total            NUMERIC(12, 2) NOT NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (bill_year, bill_no)
);

-- Letterhead image (PNG). Kept in the database so it is not in the code repository.
CREATE TABLE IF NOT EXISTS letterhead (
    id    INTEGER PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    image BYTEA NOT NULL
);

-- Bank's email address, copied onto each bill.
ALTER TABLE banks ADD COLUMN IF NOT EXISTS email TEXT NOT NULL DEFAULT '';
ALTER TABLE bills ADD COLUMN IF NOT EXISTS email TEXT NOT NULL DEFAULT '';
