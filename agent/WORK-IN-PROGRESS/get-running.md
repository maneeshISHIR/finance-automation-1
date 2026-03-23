# WIP: Get first output

## Status
`COMPLETED` (code ready; user must create Supabase project and set .env)

## Progress

| Step | Status |
| :--- | :--- |
| TASK-001: db/schema.sql, db/README, .env.example | Done |
| TASK-002: etl/config, extract, transform, load, run | Done |
| Extract + transform tested locally (98 rows) | Done |

## What you need to do

1. Create a Supabase project at supabase.com.
2. SQL Editor → paste and run `db/schema.sql`.
3. Copy `.env.example` to `.env`; set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` (Project Settings → API).
4. From repo root with venv active: `python -m etl.run`.
5. In Supabase: Table Editor → `invoices` (98 rows). Query views for aggregates.

## User Notes
*(Drop any blockers or questions here)*
