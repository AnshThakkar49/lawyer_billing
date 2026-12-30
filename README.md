# Lawyer Billing

Makes numbered bills to banks, saves them, and gives a preview, Word, PDF and print.

## Setup
1. `pip install -r requirements.txt`
2. Put `DATABASE_URL` (Neon Postgres) in `.env`.
3. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and set `APP_PASSWORD`.
4. `python init_db.py` (creates the tables, once).
5. `streamlit run app.py`

Use "Download all bills" on the dashboard regularly as a backup.

The PDF and preview use a Latin font, so Gujarati or Hindi text will not show in them.
