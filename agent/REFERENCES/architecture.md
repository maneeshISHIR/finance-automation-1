# Architecture Reference: Finance Automation Platform
## Ishir — Invoice Analytics + NL Query

---

## Goal
Build a queryable financial data platform where:
- Invoice data (Excel today, SharePoint later) is ingested into a structured database.
- Apache Superset provides visual dashboards (client-wise, monthly, entity-wise).
- A RAG/NL layer lets stakeholders query financial data in plain English.

---

## System Overview

```
[Source]                [ETL]               [Database]          [Consumers]
Excel File (.xlsx)  -->  Python ETL  -->  Supabase (Postgres)  -->  Apache Superset (dashboards)
SharePoint (later)       etl/                + pgvector              rag/ (NL → SQL via LLM)
```

---

## Stack

| Layer | Technology | Notes |
| :--- | :--- | :--- |
| Source | Excel `.xlsx` | `agent/INPUTS/`; SharePoint sync planned |
| ETL | Python 3.10+, pandas, supabase-py | Idempotent upsert keyed on `row_hash` |
| Database | Supabase (Postgres 15) | Managed; pgvector enabled for RAG embeddings |
| Visualisation | Apache Superset | **Docker Compose**; connects to Supabase via SQLAlchemy |
| NL Query (RAG) | Text-to-SQL via OpenAI / local LLM | Schema-aware prompt; Supabase as backend |
| Config | `.env` + `python-dotenv` | Secrets never in code |

---

## Portability & expandability

- **Portable:** One repo; all config via `.env` (no hardcoded paths or secrets). Dependencies in `requirements.txt` with pinned versions. Python in `.venv`; Superset via Docker. Same setup on any machine: clone → `python -m venv .venv` → `pip install -r requirements.txt` → copy `.env.example` to `.env` → run. Paths in config are relative or env-driven so the project can live anywhere.
- **Expandable:** Add sources by extending `etl/extract.py` (e.g. SharePoint) and wiring in `etl/run.py`. Add analytics by adding views in `db/schema.sql` and datasets in Superset. Add NL capabilities by extending `rag/prompts.py` or adding pgvector in `rag/embeddings.py`. Add Redis/Celery later by adding services to `docker/docker-compose.superset.yml` and env vars; no change to ETL or RAG. New env vars go in `.env.example` with a short comment.

---

## Project Layout (repo root)

```
├── etl/
│   ├── config.py          # env-driven config (paths, Supabase creds)
│   ├── extract.py         # read & validate Excel source
│   ├── transform.py       # normalise columns, types, clean nulls
│   └── load.py            # upsert to Supabase invoices table
│
├── db/
│   └── schema.sql         # DDL: invoices table + analytical views
│
├── rag/
│   ├── embeddings.py      # optional: row embedding for pgvector
│   ├── query.py           # NL → SQL via LLM prompt
│   └── cli.py             # interactive CLI for NL queries
│
├── docker/
│   └── docker-compose.superset.yml
│
├── .env.example       # All env vars; copy to .env and fill. Single source for portability.
├── requirements.txt   # Pinned deps; install in .venv
├── README.md          # Get started, run order, how to extend
└── .venv/             # Local venv; not committed
```

---

## Runtime & Docker Compose (POC/MVP)

| Component | How it runs | Notes |
| :--- | :--- | :--- |
| **Supabase** | Hosted (supabase.com) | Your invoice data. No Docker; apply `db/schema.sql`, run ETL. |
| **ETL** | Host: `python -m etl.run` in `.venv` | Reads Excel, upserts to Supabase. No container. |
| **RAG CLI** | Host: `python -m rag.cli` in `.venv` | Text-to-SQL against Supabase. No container. |
| **Superset** | **Docker Compose (2 services)** | One Postgres container with two databases: `superset` (Superset metadata) and `finance` (invoice data). ETL can use `DATABASE_URL=postgresql://postgres:...@localhost:5432/finance` or Supabase. In Superset, add the same Postgres with database `finance` for charts, or add Supabase if using hosted data. No Redis. Port 8088. |

---

## Database Schema (Supabase)

### Table: `invoices`

| Column | Type | Source Column | Notes |
| :--- | :--- | :--- | :--- |
| `id` | BIGSERIAL PK | — | auto |
| `row_hash` | TEXT UNIQUE NOT NULL | — | SHA-256 of canonical row (see below); upsert key |
| `inv_number` | TEXT | `Inv. #` | not unique (multiple line items per invoice) |
| `year_inv` | SMALLINT | `Y - Inv.` | |
| `month_inv` | TEXT | `M - Inv.` | normalised to full month name |
| `invoice_date` | DATE | `Invoice Date` | |
| `actual_invoice_date` | DATE | `Actual Invoice Date` | |
| `practice_area` | TEXT | `Practice Area` | |
| `service_line` | TEXT | `Service Lines` | |
| `revenue_type` | TEXT | `Revenue Type` | New / Repeat/Renewals |
| `account` | TEXT | `Accounts` | client name |
| `project` | TEXT | `Project` | |
| `period` | TEXT | `Period` | service period string |
| `milestone` | TEXT | `Milestone` | |
| `am` | TEXT | `AM` | account manager |
| `pm` | TEXT | `PM` | project manager |
| `bu` | TEXT | `BU` | business unit (normalised) |
| `practice` | TEXT | `Practice` | |
| `type` | TEXT | `Type` | |
| `category` | TEXT | `Category` | A / B / C |
| `entity` | TEXT | `Entity` | INC / BMC |
| `amount` | NUMERIC(12,2) | `$$` | invoice amount |
| `net_amount` | NUMERIC(12,2) | `NET $$` | |
| `hosting` | NUMERIC(12,2) | `Hosting` | |
| `media` | NUMERIC(12,2) | `Media` | |
| `out_of_pocket` | NUMERIC(12,2) | `Out-of-Pocket` | |
| `paypal_fee` | NUMERIC(12,2) | `PayPal Fee` | |
| `net_days` | SMALLINT | `Net` | payment terms |
| `due_on` | DATE | `Due On` | |
| `late_days` | SMALLINT | `Late` | days overdue |
| `status` | TEXT | `Status` | Closed / Invoiced |
| `payment_mode` | TEXT | `Payment Mode` | |
| `year_rev` | SMALLINT | `Y - Rev.` | |
| `month_rev` | TEXT | `M - Rev.` | |
| `paid_on` | DATE | `Paid On` | |
| `paid_in` | SMALLINT | `Paid In` | days to payment |
| `remarks` | TEXT | `Remarks` | |
| `created_at` | TIMESTAMPTZ | — | auto |
| `updated_at` | TIMESTAMPTZ | — | auto |

### Row identity and deduplication (no duplicate rows on re-runs)

- **Problem:** `Inv. #` is not unique (one invoice can have many line items). A composite business key is fragile. Re-running the ETL must not insert duplicates.
- **Solution:** **Row hash** — after transform, compute a deterministic hash over the full normalised row. Store in `row_hash`. Use `ON CONFLICT (row_hash) DO UPDATE` so:
  - Same file re-run → same content → same hash → existing row updated (0 new rows).
  - New/changed row → new hash → insert.
- **Canonical form:** Hash the row *after* all normalisation (so "Feb" vs "February" doesn’t change the hash). Use a stable serialisation: e.g. JSON of the row with sorted keys, or a fixed column order string. Same logical row ⇒ same string ⇒ same hash.
- **Algorithm:** `hashlib.sha256(canonical_string.encode()).hexdigest()` (stdlib only; no new dependency). Optional later: `xxhash` for speed if needed.
- **Critical:** Never hash raw Excel; always hash the **transformed** row so formatting/whitespace changes don’t create duplicate hashes.

### Views (analytical)

| View | Purpose |
| :--- | :--- |
| `v_monthly_revenue` | Total `amount` grouped by `year_inv`, `month_inv`, `entity` |
| `v_client_revenue` | Total `amount` by `account`, `year_inv`, `month_inv` |
| `v_bu_revenue` | Total `amount` by `bu`, `entity`, `year_inv`, `month_inv` |
| `v_payment_status` | Invoiced vs Closed counts + `late_days` distribution |
| `v_manager_performance` | Revenue by AM/PM |

---

## Superset Dashboards (planned)

| Dashboard | Charts | Key Dimensions |
| :--- | :--- | :--- |
| **Revenue Overview** | Monthly bar, cumulative line | `year_inv`, `month_inv`, `entity` |
| **Client Analysis** | Client revenue bar + table | `account`, time |
| **Division / Entity** | Stacked bar by BU + entity split | `bu`, `entity` |
| **Collections Health** | Status pie, payment lag histogram | `status`, `late_days`, `paid_in` |

---

## RAG / NL Query Approach

- **Method**: Text-to-SQL (schema-injected prompt → LLM → SQL → Supabase).
- **LLM**: OpenAI GPT-4o-mini (default); swappable via config.
- **Flow**: User query → prompt with schema context → LLM returns SQL → execute on Supabase → return formatted result.
- **Future**: pgvector embeddings on invoice rows for semantic similarity search.

---

## Source Evolution

| Phase | Source | Trigger |
| :--- | :--- | :--- |
| 1 (now) | Local Excel file | Manual re-run |
| 2 (next) | SharePoint via MS Graph API | Scheduled / webhook |
| 3 (future) | Real-time via Supabase Realtime | On-change |

---

## Key Constraints
- `BU` column has inconsistent values in source (`Staffing Non Tech`, `Non Tech`, `Staff: Non Tech` all mean the same thing) — normalisation required in transform step.
- `Inv. #` can be shared across rows (multiple line items per invoice) — deduplication uses `row_hash`, not invoice number.
- Entity values: `INC` and `BMC` — all dashboards should support entity-level filtering.
