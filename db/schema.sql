-- Finance Automation — Ishir. Run once in Supabase SQL Editor.
-- Idempotent: CREATE TABLE IF NOT EXISTS, CREATE OR REPLACE VIEW.

-- Invoices table (upsert key = row_hash)
CREATE TABLE IF NOT EXISTS invoices (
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
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Auto-update updated_at
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS invoices_updated_at ON invoices;
CREATE TRIGGER invoices_updated_at
  BEFORE UPDATE ON invoices
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Analytical views
-- Drop first when widening/changing column lists (Pg rejects OR REPLACE that reorders columns).
DROP VIEW IF EXISTS v_monthly_revenue CASCADE;
DROP VIEW IF EXISTS v_client_revenue CASCADE;
DROP VIEW IF EXISTS v_monthly_revenue_total CASCADE;

-- period_date = first day of invoice month (for chronological sort in Superset charts)
CREATE OR REPLACE VIEW v_monthly_revenue AS
SELECT
  year_inv,
  month_inv,
  to_date(trim(month_inv) || ' ' || year_inv::text, 'Month YYYY') AS period_date,
  entity,
  SUM(amount) AS total_amount,
  COUNT(*) AS row_count
FROM invoices
WHERE year_inv IS NOT NULL
  AND month_inv IS NOT NULL
  AND btrim(month_inv) <> ''
GROUP BY year_inv, month_inv, entity;

-- All entities combined per calendar month (use for “total revenue by month” KPIs)
CREATE OR REPLACE VIEW v_monthly_revenue_total AS
SELECT
  year_inv,
  month_inv,
  to_date(trim(month_inv) || ' ' || year_inv::text, 'Month YYYY') AS period_date,
  SUM(amount) AS total_amount,
  COUNT(*) AS row_count
FROM invoices
WHERE year_inv IS NOT NULL
  AND month_inv IS NOT NULL
  AND btrim(month_inv) <> ''
GROUP BY year_inv, month_inv;

CREATE OR REPLACE VIEW v_client_revenue AS
SELECT
  account,
  year_inv,
  month_inv,
  to_date(trim(month_inv) || ' ' || year_inv::text, 'Month YYYY') AS period_date,
  entity,
  SUM(amount) AS total_amount,
  COUNT(*) AS row_count
FROM invoices
WHERE year_inv IS NOT NULL
  AND month_inv IS NOT NULL
  AND btrim(month_inv) <> ''
GROUP BY account, year_inv, month_inv, entity;

CREATE OR REPLACE VIEW v_bu_revenue AS
SELECT bu, entity, year_inv, month_inv, SUM(amount) AS total_amount, COUNT(*) AS row_count
FROM invoices
GROUP BY bu, entity, year_inv, month_inv;

CREATE OR REPLACE VIEW v_payment_status AS
SELECT status, late_days, paid_in, COUNT(*) AS row_count, SUM(amount) AS total_amount
FROM invoices
GROUP BY status, late_days, paid_in;

CREATE OR REPLACE VIEW v_manager_performance AS
SELECT am, pm, year_inv, month_inv, entity, SUM(amount) AS total_amount, COUNT(*) AS row_count
FROM invoices
GROUP BY am, pm, year_inv, month_inv, entity;
