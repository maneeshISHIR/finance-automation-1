# Docker — one Postgres, two databases + Superset

**One Postgres container**, two databases:

- **`superset`** — Superset’s metadata (dashboards, users, saved connections).
- **`finance`** — Invoice data. Schema is applied on first start; ETL loads into this DB.

So you have **2 services**: `db` (Postgres) and `superset`. No separate “data” database service.

## Start

From project root (set `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` in `.env` if you want; defaults: postgres/postgres/superset). Optional: `TZ=Asia/Kolkata` in `.env` sets the container timezone (default in compose); restart containers after changing.

```bash
docker compose -f docker/docker-compose.superset.yml --env-file .env up -d
```

First run creates the `finance` database and applies `db/schema.sql`. Open **http://localhost:8088** and log in as `admin` / `admin`.

## ETL into local Postgres

In `.env` set:

```bash
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/finance
```

Then run:

```bash
python -m etl.run
```

Data goes into the `finance` database in the same Postgres container.

## Add the finance database in Superset

1. **Data** → **Databases** → **+ Database** → **PostgreSQL**.
2. **Host:** `db` (or `host.docker.internal` / your host IP if Superset can’t resolve `db`), **Port:** `5432`, **Database:** `finance`, **Username:** `postgres`, **Password:** (your `POSTGRES_PASSWORD`). Turn **SSL** off (local).
3. **Test connection** → **Connect**.

Then add datasets from the `finance` schema (e.g. `v_monthly_revenue`, `v_client_revenue`).

## First dashboard

1. After adding the `finance` database, go to **Data** → **Datasets** → **+ Dataset** → select database `finance`, schema **public**, table **v_monthly_revenue**.
2. **Charts** → **+ Chart** → that dataset → **Bar Chart** → Dimensions: `month_inv`, `entity`; Metric: `SUM(total_amount)` → **Save**.
3. **Dashboards** → **+ Dashboard** → add the chart.

## Stop

```bash
docker compose -f docker/docker-compose.superset.yml down
```

Use `down -v` to remove the volume (resets both databases).
