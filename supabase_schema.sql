-- Run this in your Supabase SQL editor

CREATE TABLE payee_accounts (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    label TEXT NOT NULL,
    account_type TEXT NOT NULL DEFAULT 'S/B',
    account_number TEXT NOT NULL,
    bank_name TEXT,
    ifsc TEXT,
    is_default BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE bills (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    bill_no INTEGER NOT NULL,
    bill_year INTEGER NOT NULL,
    bill_date DATE NOT NULL,
    recipient_bank TEXT NOT NULL,
    branch TEXT NOT NULL,
    taluka TEXT,
    district TEXT,
    subject TEXT NOT NULL,
    client_name TEXT NOT NULL,
    property_details TEXT,
    payee_account_id UUID REFERENCES payee_accounts(id),
    total_amount NUMERIC(12, 2) NOT NULL,
    amount_in_words TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE bill_items (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    bill_id UUID REFERENCES bills(id) ON DELETE CASCADE,
    description TEXT NOT NULL,
    amount NUMERIC(12, 2) NOT NULL,
    sort_order INTEGER DEFAULT 0
);

-- Indexes
CREATE INDEX idx_bills_year ON bills(bill_year);
CREATE INDEX idx_bills_created ON bills(created_at DESC);
CREATE INDEX idx_bill_items_bill ON bill_items(bill_id);
