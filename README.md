# Finance Automation — Ishir

Invoice analytics: ETL from Excel → Supabase, dashboards in Apache Superset, natural-language queries via RAG. Portable (config in `.env`, pinned deps) and expandable (add sources, views, dashboards without rewriting).

## Prerequisites

- Python 3.10+
- Docker & Docker Compose
- Supabase project (create at supabase.com)
- (Optional) OpenAI API key for RAG

## Get started (portable setup)

```bash
# Clone, then from repo root:
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env: set SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY (see db/README.md).
```

## First-time run (see output quickly)

1. **Create a Supabase project** at [supabase.com](https://supabase.com) (see `db/README.md`).
2. **Apply the schema:** Supabase dashboard → SQL Editor → paste contents of `db/schema.sql` → Run.
3. **Set credentials in `.env`:** `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` (Project Settings → API).
4. **Run ETL:** `python -m etl.run` — loads the invoice Excel from `agent/INPUTS/` into Supabase.
5. **Check data:** Supabase → Table Editor → `invoices` (98 rows). Views `v_monthly_revenue`, `v_client_revenue`, etc. return aggregates.

Optional: start Superset (`docker compose -f docker/docker-compose.superset.yml up -d`), add Supabase as a database in the UI, then build dashboards from the views.

## Run order

| Step | Command / action |
| :--- | :--- |
| 1. Schema | Apply `db/schema.sql` in Supabase SQL Editor (once per project). |
| 2. ETL | `python -m etl.run` — loads Excel from path in config into Supabase. |
| 3. Superset | `docker compose -f docker/docker-compose.superset.yml up -d` — then add Supabase as a DB in the UI, register views as datasets. |
| 4. RAG | `python -m rag.cli` — interactive NL queries (needs `OPENAI_API_KEY` + `DATABASE_URL` in `.env`). |
| 5. AI report | `./shell-files/generate-finance-ai-report.sh` or `python -m rag.cli report --out reports/out.md` — read-only DB snapshot + analyst Markdown (same env vars). |

See `docker/README.md` for Superset details; `db/README.md` for schema; `agent/REFERENCES/architecture.md` for full design.

## Layout (expandable)

- **`etl/`** — Extract (Excel/other) → transform → load to Supabase. Add new sources in `extract.py` and wire in `run.py`.
- **`db/`** — DDL and views. Add views in `schema.sql`, then register as Superset datasets.
- **`rag/`** — NL → SQL (`cli` / `ask`) and read-only AI analyst reports (`report`). Extend prompts or add pgvector in `embeddings.py`.
- **`docker/`** — Superset (and optional Redis/Celery later) via Compose. Add services in the same compose file when needed.

All configuration via `.env`; add new vars to `.env.example` with a comment.
