# TASK-001: Database Schema & Supabase Setup

## Stage
**MVP** — this schema will serve all downstream tasks. Must be clean and reusable.

## Objective
Create the Supabase PostgreSQL schema for the finance automation platform. This task produces the DDL and documents how to apply it to a fresh Supabase project.

## Deliverables
1. `db/schema.sql` — complete DDL:
   - `invoices` table with all columns per the architecture reference, including `row_hash TEXT UNIQUE NOT NULL` (deduplication key).
   - `updated_at` auto-update trigger.
   - Unique constraint on `row_hash` only (used for upsert; see architecture "Row identity and deduplication"). No unique on `inv_number` — multiple line items can share the same invoice number.
   - All 5 analytical views (`v_monthly_revenue`, `v_client_revenue`, `v_bu_revenue`, `v_payment_status`, `v_manager_performance`).
2. `db/README.md` — one-page guide: how to create a Supabase project, enable pgvector, and apply this schema using the Supabase SQL editor or CLI.
3. **`.env.example`** — project root already has a template; ensure it includes Supabase vars (`SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`) and a one-line note on where to find them in the Supabase dashboard. Add or adjust only if missing.

## Constraints
- Schema must be idempotent: use `CREATE TABLE IF NOT EXISTS` and `CREATE OR REPLACE VIEW`.
- `BU` values in source are inconsistent — the schema does **not** enforce an enum on `bu`; normalisation happens in the ETL (TASK-002).
- Column names in the DB use snake_case. Mapping to source Excel columns is in `REFERENCES/architecture.md`.

## Acceptance Criteria
- `schema.sql` runs without error on a fresh Supabase project.
- All views return rows when the `invoices` table is populated.
- `.env.example` covers every credential needed by the ETL and RAG layers.

## References
- `REFERENCES/architecture.md` → Database Schema section
