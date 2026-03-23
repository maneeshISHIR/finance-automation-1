# Database (Supabase)

Your invoice data lives in Supabase (hosted Postgres). No Docker here.

## 1. Create a Supabase project

1. Go to [supabase.com](https://supabase.com) → Sign in → **New project**.
2. Pick org, name, password for the `postgres` user, region. Create.
3. Wait for the project to be ready.

## 2. Get credentials (for `.env`)

- **Project URL:** Project Settings → API → **Project URL** → `SUPABASE_URL`.
- **anon key:** Project Settings → API → **Project API keys** → `anon` **public** → `SUPABASE_ANON_KEY`.
- **service_role key:** Same page → `service_role` **secret** → `SUPABASE_SERVICE_ROLE_KEY`.
- **Database connection string (for RAG / Superset):** Project Settings → **Database** → **Connection string** → **URI**. Use this as `DATABASE_URL` (and in Superset when adding the database).

## 3. Apply the schema

1. In the Supabase dashboard: **SQL Editor** → New query.
2. Paste the contents of `db/schema.sql`.
3. Run. You should see success; the `invoices` table and analytical views are created (including `v_monthly_revenue_total` for month-only totals and `period_date` on revenue views for Superset time axes).

## 4. Optional: enable pgvector

For future RAG/embeddings: SQL Editor → run `CREATE EXTENSION IF NOT EXISTS vector;`. Not required for the current ETL or dashboards.

## Layout

- **`schema.sql`** — DDL for `invoices` and analytical views. Idempotent (safe to re-run).
