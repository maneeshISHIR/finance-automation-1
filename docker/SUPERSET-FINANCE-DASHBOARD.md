# Superset: Finance revenue dashboard (month, client, entity)

Connect Superset to the **`finance`** Postgres database (same as `DATABASE_URL`), then build datasets from the views below. Column meanings: **`account`** = client, **`amount`** / **`total_amount`** = invoice $, **`entity`** = INC / BMC, **`month_inv`** + **`year_inv`** = invoice month, **`period_date`** = first day of that month (use for x-axis ordering).

**Full dataset list (RAG + reports aligned):** see **[SUPERSET-DATASETS-AND-RAG.md](./SUPERSET-DATASETS-AND-RAG.md)** — import **`invoices`** plus all `v_*` views so charts match what Text-to-SQL can use.

**Apply schema updates:** If `period_date` or `v_monthly_revenue_total` are missing, run [`db/schema.sql`](../db/schema.sql) on your `finance` database (Superset → SQL Lab, or `psql`).

---

## Step-by-step checklist (do in this order)

### Part A — Database & connection

1. Confirm `finance` has views: run [`db/schema.sql`](../db/schema.sql) (SQL Lab or `psql`) if needed.
2. Superset: **Settings** → **Database connections** → **+ Database** → add Postgres **finance** (connection string from `.env` `DATABASE_URL`, database name `finance`).
3. **Test connection** → **Save**.

### Part B — Three datasets

4. **Data** → **Datasets** → **+ Dataset** → Database **finance** → Schema **public** → Table **`v_monthly_revenue_total`** → **Add** → set a friendly name (e.g. **Monthly revenue total**).
5. Repeat: **`v_monthly_revenue`** → name e.g. **Monthly revenue by entity**.
6. Repeat: **`v_client_revenue`** → name e.g. **Client revenue**.
7. Open each dataset → **⋮** → **Edit dataset** → **Sync columns from source**. Ensure **`period_date`** is typed as **Temporal / DATETIME** if Superset asks.

### Part C — Chart 1: Total revenue by month

8. **Charts** → **+ Chart** → Dataset **Monthly revenue total**.
9. Viz: **Line Chart** (or **Time-series Bar**).
10. **X-axis / Time**: **`period_date`**.
11. **Metric**: **SUM** of **`total_amount`** (add metric if missing).
12. No extra dimensions (one line = all revenue).
13. **Update chart** → **Save** → name e.g. `Total revenue by month`.

### Part D — Chart 2: Revenue by client (for a selected month)

14. **+ Chart** → Dataset **Client revenue**.
15. Viz: **Bar Chart** (enable **horizontal bars** if you prefer).
16. **X-axis**: **`account`** (client). Do **not** put **`account`** again under Dimensions.
17. **Metric**: **SUM(`total_amount`)**.
18. **Filters** (chart tab): **none** — month will be a dashboard filter later.
19. **Save** → e.g. `Revenue by client`.

### Part E — Chart 3: One client’s trend over time

20. **+ Chart** → Dataset **Client revenue**.
21. Viz: **Line Chart**.
22. **X-axis / Time**: **`period_date`**.
23. **Metric**: **SUM(`total_amount`)**.
24. **Dimensions**: optional **`entity`** for two lines (INC/BMC); do **not** add **`account`** here.
25. **Save** → e.g. `Client revenue trend`.

### Part F — Chart 4: Entity mix per month (stacked)

26. **+ Chart** → Dataset **Monthly revenue by entity**.
27. Viz: **Bar Chart** → **Stacked** (or stacked **Area**).
28. **X-axis**: **`period_date`**.
29. **Breakdown / Series / Dimensions**: **`entity`**.
30. **Metric**: **SUM(`total_amount`)**.
31. **Save** → e.g. `Revenue by entity per month`.

### Part G — Chart 5: Single entity trend

32. **+ Chart** → Dataset **Monthly revenue by entity**.
33. Viz: **Line Chart**.
34. **X-axis**: **`period_date`**.
35. **Metric**: **SUM(`total_amount`)**.
36. **No** breakdown dimension (single series).
37. **Save** → e.g. `Entity revenue trend`.

### Part H — Dashboard & native filters

38. **Dashboards** → **+ Dashboard** → name e.g. **Finance revenue** → **Save**.
39. **Edit dashboard** → **Edit dashboard** (pencil) → **+** → add all five charts.
40. **+** → **Filter** (Native filter):
    - **`year_inv`** — scope to datasets **Client revenue** (and any chart that should filter by year).
    - **`month_inv`** — scope to **Client revenue** and link only to **Revenue by client** (chart 2) if you don’t want to blank the trend charts.
41. Add Native filter **`account`** — **single value**, scoped to **Client revenue**, applied only to **Client revenue trend** (chart 3).
42. Add Native filter **`entity`** — **single value**, scoped to **Monthly revenue by entity**, applied only to **Entity revenue trend** (chart 5).
43. **Save** the dashboard.

**Tip:** If chart 2 errors with filters, remove **all filters inside the chart’s Data tab** and rely only on Native filters ([SUPERSET-CHARTS-STEPS.md](./SUPERSET-CHARTS-STEPS.md)).

---

## 1. Datasets to create

| Dataset name (suggested) | Physical table / view | Purpose |
|--------------------------|----------------------|---------|
| **Monthly revenue total** | `v_monthly_revenue_total` | Month-wise total revenue (all clients / entities) |
| **Monthly revenue by entity** | `v_monthly_revenue` | Entity stack or filter per month |
| **Client revenue** | `v_client_revenue` | Client breakdown + trends |

**Steps:** **Data** → **Datasets** → **+ Dataset** → Database **finance** → Schema **public** → pick table → **Add**. Open each dataset → **⋮** → **Edit dataset** → **Sync columns from source** (after any DB migration).

---

## 2. Month-wise total revenue

- **Charts** → **+ Chart** → Dataset **Monthly revenue total**
- **Type:** **Time-series Bar** or **Line Chart**
- **Time column:** **`period_date`** (set as **Temporal** in dataset if needed)
- **Metric:** `SUM(total_amount)` (create if missing: **Custom SQL** `SUM(total_amount)` or **Column** aggregation **Sum** on `total_amount`)
- **Dimensions:** leave empty for a single series (total only)
- **Save** as e.g. *Total revenue by month*

**Tip:** Prefer **`period_date`** on the x-axis so months sort in calendar order. If you use **`month_inv`** only, sort can be alphabetical unless you apply a custom sort.

---

## 3. Selected month: revenue breakdown by client

- **Dataset:** **Client revenue** (`v_client_revenue`)
- **Type:** **Bar Chart** (horizontal works well) or **Pie Chart**
- **X-Axis:** **`account`**
- **Dimensions:** do **not** duplicate `account`; optional **`entity`** if you want stacked segments per client
- **Metric:** **`SUM(total_amount)`**
- **Chart filters:** leave **empty** (use dashboard filter instead)

**Dashboard filter (month selector):**

1. **Dashboards** → create/open **Finance revenue** → **Edit dashboard**
2. **+** → **Filter** (Native filter)
3. Add filters:
   - **`year_inv`** (single or multi select) scoped to **Client revenue**
   - **`month_inv`** (single or multi select), same scope — values are full names (e.g. `February`)
4. Scope these filters to the “breakdown by client” chart (and any other chart that should respect “selected month”)

Changing **year_inv** + **month_inv** updates the client breakdown.

---

## 4. Selected client: revenue trend over time

- **Dataset:** **Client revenue**
- **Type:** **Line Chart** or **Time-series Line**
- **X-Axis / Time:** **`period_date`**
- **Metric:** **`SUM(total_amount)`**
- **Dimensions:** optional **`entity`** as separate lines; omit **`account`** from dimensions (you will filter one client)

**Dashboard filter:**

- Add Native filter **`account`** (list from **Client revenue**), **single select**, scoped to this chart.
- Optionally add **year_inv** range filter if you want to zoom the trend.

Result: pick a client → line shows that client’s totals month by month.

---

## 5. Entity-wise breakdown per month

- **Dataset:** **Monthly revenue by entity** (`v_monthly_revenue`)
- **Type:** **Bar Chart → Stacked** or **Area Chart (stacked)**
- **X-Axis / Time:** **`period_date`** (or `month_inv` + sort by `period_date` in **Customize** if needed)
- **Dimensions / Series:** **`entity`**
- **Metric:** **`SUM(total_amount)`**

Shows each month’s bar (or area) split by **INC** vs **BMC** (or other entity values).

---

## 6. One entity: trend over months

- **Dataset:** **Monthly revenue by entity**
- **Type:** **Line Chart**
- **X-Axis / Time:** **`period_date`**
- **Metric:** **`SUM(total_amount)`**
- **Dimensions:** leave empty (one series)

**Dashboard filter:**

- Native filter **`entity`** (single select) on **Monthly revenue by entity**, scoped to this chart only.

---

## 7. Suggested single dashboard layout

| Position | Chart | Native filters scoped to it |
|---------|--------|-----------------------------|
| Top | **Total revenue by month** (`v_monthly_revenue_total`) | optional global **year_inv** |
| Row 2 left | **Revenue by client** (selected month) | **year_inv**, **month_inv** |
| Row 2 right | **Entity stack per month** | optional **year_inv** |
| Row 3 | **Client trend** (line) | **account** |
| Row 4 | **Single entity trend** (line) | **entity** |

Use one **year_inv** filter **scoped to all charts** if you want the whole board on one year; use **month_inv** only where needed so the client breakdown chart does not constrain the full-year trend charts (unless you want that).

---

## Troubleshooting

- **DB engine error on filtered charts:** Remove in-chart **Filters**; use **Native filters** only (see [SUPERSET-CHARTS-STEPS.md](./SUPERSET-CHARTS-STEPS.md)).
- **`month_inv` values:** Must match DB (e.g. `February`, not `2`).
- **Empty charts:** Run ETL; confirm `SELECT COUNT(*) FROM invoices` and views in SQL Lab.
