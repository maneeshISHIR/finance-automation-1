# TASK-003: Apache Superset Setup & Supabase Connection

## Stage
**POC/MVP** — minimal Docker; one Superset container. Data lives in Supabase (hosted).

## Objective
Run Apache Superset in a single Docker container. Superset uses SQLite inside the container for its own metadata (dashboards, users). Connect Superset to the hosted Supabase database in the UI and register the 5 analytical views as datasets — ready for TASK-004.

## Deliverables

1. **`docker/docker-compose.superset.yml`** — two services:
   - `db`: Postgres 15 for **Superset’s metadata only** (dashboards, users). Not your invoice data; that stays in Supabase.
   - `superset`: official `apache/superset` image; points at `db` via `SUPERSET_SQLALCHEMY_DATABASE_URI`. Single container command: db upgrade → init → create-admin (idempotent) → run server. Port `8088`.
   - No Redis. Optional `.env` for `SUPERSET_DB_*` and `SUPERSET_SECRET_KEY`; defaults work.

2. **`docker/README.md`** — how to start, log in (default admin/admin), add Supabase as a PostgreSQL connection in the UI, register the 5 views as datasets.

No `superset_config.py`, no `init_superset.sh`. Postgres for metadata (not SQLite) so the setup matches typical deployments.

## Supabase connection (in Superset UI)
User adds the Supabase connection string (from Supabase project → Settings → Database) in Settings → Database Connections. Format: `postgresql+psycopg2://...?sslmode=require`.

## Acceptance Criteria
- `docker compose -f docker/docker-compose.superset.yml up -d` starts one container; UI at `http://localhost:8088`.
- Admin login works (admin / admin or as set in compose).
- User can add Supabase and "Test Connection" passes.
- All 5 views appear when adding a dataset.

## Pre-requisites
- TASK-001 complete (schema and views in Supabase).
- TASK-002 complete (data loaded).
- Docker and Docker Compose installed.

## References
- `REFERENCES/architecture.md` → Runtime & Docker Compose
