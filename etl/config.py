"""Load settings from .env."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Paths: prefer env; fallback relative to repo root (parent of etl/)
_REPO_ROOT = Path(__file__).resolve().parent.parent
ETL_INPUT_PATH = os.getenv("ETL_INPUT_PATH") or str(
    _REPO_ROOT / "agent" / "INPUTS" / "Invoice Sheet Feb 26.xlsx"
)

# ETL destination: one of (DATABASE_URL) or (SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY)
# DATABASE_URL = Postgres connection string (e.g. postgresql://postgres:postgres@localhost:5432/finance for local Docker)
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
