"""Load DB schema + views for LLM context."""

import logging

# Schema summary aligned with db/schema.sql (invoices table + 6 analytical views)
_INVOICES_COLUMNS = """
invoices (
  id BIGSERIAL PRIMARY KEY,
  row_hash TEXT UNIQUE NOT NULL,
  inv_number TEXT,
  year_inv SMALLINT,
  month_inv TEXT,
  invoice_date DATE,
  actual_invoice_date DATE,
  practice_area TEXT,
  service_line TEXT,
  revenue_type TEXT,
  account TEXT,
  project TEXT,
  period TEXT,
  milestone TEXT,
  am TEXT,
  pm TEXT,
  bu TEXT,
  practice TEXT,
  type TEXT,
  category TEXT,
  entity TEXT,
  amount NUMERIC(12,2),
  net_amount NUMERIC(12,2),
  hosting NUMERIC(12,2),
  media NUMERIC(12,2),
  out_of_pocket NUMERIC(12,2),
  paypal_fee NUMERIC(12,2),
  net_days SMALLINT,
  due_on DATE,
  late_days SMALLINT,
  status TEXT,
  payment_mode TEXT,
  year_rev SMALLINT,
  month_rev TEXT,
  paid_on DATE,
  paid_in SMALLINT,
  remarks TEXT,
  created_at TIMESTAMPTZ,
  updated_at TIMESTAMPTZ
)
- account = client name; amount = invoice amount; entity = INC or BMC; am = account manager; pm = project manager; bu = business unit.
"""

# Permanent data dictionary for Text-to-SQL (keep in sync with db/schema.sql).
_VIEWS_DESCRIPTION = """
Analytical views — prefer these for revenue totals; use `invoices` for line-level / non-aggregated fields.

v_monthly_revenue_total (
  year_inv SMALLINT, month_inv TEXT, period_date DATE, total_amount NUMERIC, row_count BIGINT
)
- One row per calendar month, ALL entities combined. Use for: "total company revenue by month", "MoM total".

v_monthly_revenue (
  year_inv, month_inv, period_date, entity TEXT, total_amount, row_count
)
- One row per month PER entity (e.g. INC, BMC). Use for: "revenue by entity over time", stacked-style questions.

v_client_revenue (
  account TEXT, year_inv, month_inv, period_date, entity, total_amount, row_count
)
- account = client name. Use for: "top clients", "revenue for client X by month", client trends.

v_bu_revenue ( bu TEXT, entity, year_inv, month_inv, total_amount, row_count )
- Business unit rollup (no period_date column; filter by year_inv, month_inv).

v_payment_status ( status TEXT, late_days SMALLINT, paid_in SMALLINT, row_count, total_amount )
- Payment / aging buckets.

v_manager_performance ( am TEXT, pm TEXT, year_inv, month_inv, entity, total_amount, row_count )
- Revenue by account manager / project manager.

QUERY STRATEGY (match the AI report logic where possible):
- Company-wide monthly revenue (no entity split): v_monthly_revenue_total, not v_monthly_revenue.
- Monthly revenue split by INC/BMC: v_monthly_revenue.
- Client ranking or client time series: v_client_revenue (filter account with exact names from sample list).
- BU trends: v_bu_revenue; payment mix: v_payment_status; AM/PM: v_manager_performance.
- Line items, invoice dates, one row per invoice line: invoices.
"""



_log = logging.getLogger(__name__)

# Max distinct values to include in catalog (keeps prompt size bounded)
_CATALOG_ACCOUNT_LIMIT = 40
_CATALOG_MONTH_YEAR_LIMIT = 20
_CATALOG_ENTITY_LIMIT = 10
_CATALOG_BU_LIMIT = 20


def _get_data_catalog() -> str:
    """Fetch sample distinct values from the DB so the LLM uses real values, not placeholders like 'client 1'."""
    try:
        from rag.config import DATABASE_URL
        if not DATABASE_URL:
            return ""
        import psycopg2
        conn = psycopg2.connect(DATABASE_URL)
        catalog_parts = []
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT DISTINCT account FROM invoices WHERE account IS NOT NULL ORDER BY account LIMIT %s",
                    (_CATALOG_ACCOUNT_LIMIT,),
                )
                accounts = [r[0] for r in cur.fetchall() if r[0]]
                if accounts:
                    catalog_parts.append("account (client names): " + ", ".join(repr(a) for a in accounts))
                cur.execute(
                    "SELECT DISTINCT month_inv FROM invoices WHERE month_inv IS NOT NULL ORDER BY month_inv LIMIT %s",
                    (_CATALOG_MONTH_YEAR_LIMIT,),
                )
                months = [r[0] for r in cur.fetchall() if r[0]]
                if months:
                    catalog_parts.append("month_inv: " + ", ".join(repr(m) for m in months))
                cur.execute(
                    "SELECT DISTINCT year_inv FROM invoices WHERE year_inv IS NOT NULL ORDER BY year_inv DESC LIMIT %s",
                    (_CATALOG_MONTH_YEAR_LIMIT,),
                )
                years = [r[0] for r in cur.fetchall() if r[0] is not None]
                if years:
                    catalog_parts.append("year_inv: " + ", ".join(str(y) for y in years))
                cur.execute(
                    "SELECT DISTINCT entity FROM invoices WHERE entity IS NOT NULL AND btrim(entity) <> '' "
                    "ORDER BY entity LIMIT %s",
                    (_CATALOG_ENTITY_LIMIT,),
                )
                entities = [r[0] for r in cur.fetchall() if r[0]]
                if entities:
                    catalog_parts.append("entity: " + ", ".join(repr(e) for e in entities))
                cur.execute(
                    "SELECT DISTINCT bu FROM invoices WHERE bu IS NOT NULL AND btrim(bu) <> '' "
                    "ORDER BY bu LIMIT %s",
                    (_CATALOG_BU_LIMIT,),
                )
                bus = [r[0] for r in cur.fetchall() if r[0]]
                if bus:
                    catalog_parts.append("bu: " + ", ".join(repr(b) for b in bus))
        finally:
            conn.close()
        if not catalog_parts:
            return ""
        return "Sample values in data (use these exact values in filters; do not invent 'client 1' or similar):\n" + "\n".join(catalog_parts)
    except Exception as e:
        _log.warning("Could not build data catalog: %s", e)
        return ""


def get_schema_context() -> str:
    """Build a compact schema string for the Text-to-SQL system prompt."""
    catalog = _get_data_catalog()
    catalog_block = f"\n{catalog}\n" if catalog else ""
    return f"""Ishir invoice data. PostgreSQL database.

Table:
{_INVOICES_COLUMNS.strip()}

{_VIEWS_DESCRIPTION.strip()}
{catalog_block}"""
