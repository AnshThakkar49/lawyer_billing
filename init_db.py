"""Create the database tables. Safe to run more than once."""
from utils.db import init_schema

init_schema()
print("Database tables are ready.")
