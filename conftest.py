"""Keep unit/API validation tests independent from a developer's local database."""
import os

# app.database reads DATABASE_URL at import time. The API tests replace the
# database dependency and never connect; SQLite is only a safe placeholder.
os.environ["DATABASE_URL"] = "sqlite:///./.pytest-unused.db"
