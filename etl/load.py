"""Upsert DataFrame to invoices table (Supabase or local Postgres via DATABASE_URL)."""

import logging
from datetime import date, datetime

import pandas as pd

from etl.config import DATABASE_URL, SUPABASE_SERVICE_ROLE_KEY, SUPABASE_URL

logger = logging.getLogger(__name__)

TABLE_COLUMNS = [
    "row_hash",
    "inv_number",
    "year_inv",
    "month_inv",
    "invoice_date",
    "actual_invoice_date",
    "practice_area",
    "service_line",
    "revenue_type",
    "account",
    "project",
    "period",
    "milestone",
    "am",
    "pm",
    "bu",
    "practice",
    "type",
    "category",
    "entity",
    "amount",
    "net_amount",
    "hosting",
    "media",
    "out_of_pocket",
    "paypal_fee",
    "net_days",
    "due_on",
    "late_days",
    "status",
    "payment_mode",
    "year_rev",
    "month_rev",
    "paid_on",
    "paid_in",
    "remarks",
]


def _serialise_value(v):
    if v is None or pd.isna(v) or (isinstance(v, float) and v != v):
        return None
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    if isinstance(v, pd.Timestamp):
        return v.isoformat()
    if isinstance(v, int) and not isinstance(v, bool):
        return v
    if isinstance(v, float) and not isinstance(v, bool):
        return int(v) if v == int(v) else v
    try:
        return int(v)
    except (ValueError, TypeError, AttributeError):
        pass
    return v


def _load_via_psycopg2(df: pd.DataFrame, url: str) -> tuple[int, int]:
    import psycopg2
    from psycopg2.extras import execute_values

    cols = [c for c in TABLE_COLUMNS if c in df.columns]
    cols_str = ", ".join(f'"{c}"' for c in cols)
    update_cols = [c for c in cols if c != "row_hash"]
    set_clause = ", ".join(f'"{c}"=EXCLUDED."{c}"' for c in update_cols)
    sql = f"""
        INSERT INTO invoices ({cols_str})
        VALUES %s
        ON CONFLICT (row_hash) DO UPDATE SET {set_clause}
    """
    rows = []
    for _, row in df.iterrows():
        rows.append(tuple(_serialise_value(row.get(c)) for c in cols))

    conn = psycopg2.connect(url)
    try:
        with conn.cursor() as cur:
            execute_values(cur, sql, rows, page_size=100)
        conn.commit()
    finally:
        conn.close()
    logger.info("Upserted %s rows via Postgres (re-run = updates)", len(rows))
    return len(rows), 0


def _load_via_supabase(df: pd.DataFrame) -> tuple[int, int]:
    from supabase import create_client

    client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
    rows = []
    for _, row in df.iterrows():
        d = {}
        for col in TABLE_COLUMNS:
            if col not in row:
                continue
            d[col] = _serialise_value(row[col])
        rows.append(d)
    if not rows:
        logger.warning("No rows to load")
        return 0, 0
    client.table("invoices").upsert(rows, on_conflict="row_hash", ignore_duplicates=False)
    logger.info("Upserted %s rows to Supabase", len(rows))
    return len(rows), 0


def load(df: pd.DataFrame) -> tuple[int, int]:
    """Upsert rows. Uses DATABASE_URL (Postgres) if set, else Supabase."""
    if not len(df):
        logger.warning("No rows to load")
        return 0, 0

    if DATABASE_URL:
        return _load_via_psycopg2(df, DATABASE_URL)
    if SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY:
        return _load_via_supabase(df)
    raise RuntimeError("Set DATABASE_URL (local Postgres) or SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY")
