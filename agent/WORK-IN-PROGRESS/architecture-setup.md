# WIP: Architecture setup (folders + Docker Compose)

## Status
`COMPLETED`

## Progress

| Step | Status |
| :--- | :--- |
| Clarify Docker usage in architecture doc | Done |
| Add "Runtime & Docker Compose" section | Done |
| Scaffold `etl/` (config, extract, transform, load, run) | Done |
| Scaffold `db/` (README; schema.sql in TASK-001) | Done |
| Scaffold `rag/` (query, cli, prompts, schema_context) | Done |
| Add `docker/docker-compose.superset.yml` | Done |
| Add `docker/README.md` | Done |

## Docker Compose usage (POC/MVP)

- **Two services:** Postgres (Superset metadata only) + Superset app. Your data = Supabase (hosted). No Redis. Postgres for metadata (not SQLite) to match typical deployments.
- Start: `docker compose -f docker/docker-compose.superset.yml up -d`. Defaults work; optional `.env` for `SUPERSET_DB_*`, `SUPERSET_SECRET_KEY`.
- See `docker/README.md` for adding Supabase in the UI.

## User Notes
*(Drop approvals or changes here)*
