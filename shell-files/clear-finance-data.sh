#!/usr/bin/env bash
# Clear invoice rows in the finance DB, then re-apply db/schema.sql (views, triggers).
# Run ETL afterward for a fresh import.
# Usage: from repo root: ./shell-files/clear-finance-data.sh
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -f .venv/bin/python ]; then
  echo "Missing .venv — run: python -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
  exit 1
fi

DATABASE_URL="$(
  .venv/bin/python -c "from etl.config import DATABASE_URL; print(DATABASE_URL or '')"
)"
if [ -z "$DATABASE_URL" ]; then
  echo "DATABASE_URL not set in .env" >&2
  exit 1
fi

if ! command -v psql >/dev/null 2>&1; then
  echo "psql not found — install PostgreSQL client tools to apply db/schema.sql" >&2
  exit 1
fi

.venv/bin/python -c "
from etl.config import DATABASE_URL
import psycopg2
import sys
if not DATABASE_URL:
    sys.exit('DATABASE_URL not set in .env')
conn = psycopg2.connect(DATABASE_URL)
conn.autocommit = True
cur = conn.cursor()
cur.execute('TRUNCATE invoices;')
print('Cleared invoices table.')
conn.close()
"

echo "Applying db/schema.sql ..."
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f db/schema.sql
echo "Done. Run ETL / import when ready."
