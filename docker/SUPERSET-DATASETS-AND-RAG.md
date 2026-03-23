# Superset datasets aligned with RAG & analytical reports

Use one Postgres database connection: **`finance`** (same as **`DATABASE_URL`** in `.env`).  
RAG Text-to-SQL is documented against **`invoices`** plus the analytical **views** in [`db/schema.sql`](../db/schema.sql) and [`rag/schema_context.py`](../rag/schema_context.py). Adding the **same** tables/views as Superset datasets keeps charts, SQL Lab, exports, and mental model aligned with what the LLM is allowed to query.

---

## 1. What to import (order recommended)

Import as **Data → Datasets → + Dataset → Database `finance` → Schema `public` → Table**.

| # | Physical object | Suggested dataset name | Superset (charts) | RAG / reports |
|---|----------------|------------------------|--------------------|---------------|
| 1 | **`invoices`** | **Invoices (detail)** | Drill-down tables; line lists; avoid huge aggregates without filters | **Primary** table for NL→SQL line-item questions |
| 2 | **`v_monthly_revenue_total`** | **Monthly revenue total** | Month KPIs, one line total | Monthly totals; “total revenue by month” |
| 3 | **`v_monthly_revenue`** | **Monthly revenue by entity** | Stacked bars by entity; entity trends | Revenue by month **and** entity |
| 4 | **`v_client_revenue`** | **Client revenue** | Client breakdown; client time trends | Revenue by **client** (`account`), time, entity |
| 5 | **`v_bu_revenue`** | **BU revenue** | Business-unit charts | Revenue by **bu** and time |
| 6 | **`v_payment_status`** | **Payment status** | Status / aging / paid_in | Invoiced vs closed; **late_days**, **paid_in** |
| 7 | **`v_manager_performance`** | **Manager performance** | AM/PM leaderboards | Revenue by **am** / **pm** and time |

**Minimum for the revenue dashboard:** rows **2–4** (see [SUPERSET-FINANCE-DASHBOARD.md](./SUPERSET-FINANCE-DASHBOARD.md)).

**Full parity with RAG:** add **1** and **5–7** so anything you can ask in natural language has a matching dataset for charts or CSV exports.

---

## 2. Step-by-step in Superset

### A. Database

1. **Settings** (gear) → **Database connections** → **+ Database**.
2. **SQLAlchemy URI:** same as `.env` `DATABASE_URL` (database name must be **`finance`** for invoice data).
3. **Test connection** → **Connect**.

*(If you run Superset in Docker and Postgres on the host, URI host is often `host.docker.internal` or the host IP, not `localhost` from inside the container.)*

### B. Datasets (repeat for each row in the table above)

4. **Data** → **Datasets** → **+ Dataset**.
5. Choose database **finance**, schema **public**, table **`invoices`** (then repeat for each view).
6. Click **Add**.
7. Optional: click the dataset → **⋮** → **Edit dataset** → set a clear **table name** / description for your team.

### C. Sync metadata (important after `schema.sql` changes)

8. Open each dataset → **⋮** → **Edit dataset** → **Sync columns from source**.
9. For any dataset with **`period_date`**, set column type to **DATETIME / Temporal** if Superset mis-detects it.

### D. Certify / document (optional)

10. In **Edit dataset**, add a **description** (e.g. “RAG: use for client×month aggregates; column `account` = client”).
11. **Save**.

---

## 3. Column cheat sheet (shared with RAG)

| Column | Meaning |
|--------|--------|
| **`account`** | Client name |
| **`amount`** | Line amount (`invoices`); pre-aggregated sums use **`total_amount`** |
| **`entity`** | Legal entity (e.g. INC / BMC) |
| **`year_inv`**, **`month_inv`** | Invoice year / month (month is full name, e.g. February) |
| **`period_date`** | First day of invoice month (time axis on views that have it) |
| **`bu`** | Business unit |
| **`am`**, **`pm`** | Account / project manager |
| **`status`**, **`late_days`**, **`paid_in`** | Payment / aging (see `v_payment_status`) |

---

## 4. SQL Lab & reports

- **SQL Lab** → **SQL Editor**: run `SELECT * FROM v_client_revenue LIMIT 100` against **finance**.
- Save queries as **Saved queries** and use **Download CSV** for one-off reports.
- Scheduled reports/emails: see [SUPERSET-PUBLISH-AND-EMAIL-REPORTS.md](./SUPERSET-PUBLISH-AND-EMAIL-REPORTS.md).

---

## 5. Troubleshooting

- **No tables / empty schema:** Run ETL; confirm `\dt` / `SELECT COUNT(*) FROM invoices` on `finance`.
- **Missing views:** Run [`db/schema.sql`](../db/schema.sql) on **`finance`** (SQL Lab or `psql`).
- **Timezone / JDBC:** Do not add `TimeZone=` to the URI if the server rejects it; set container `TZ` in compose (see [docker-compose.superset.yml](./docker-compose.superset.yml)) or leave server default.
