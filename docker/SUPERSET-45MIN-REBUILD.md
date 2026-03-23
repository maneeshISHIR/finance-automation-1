# Superset: 45-minute rebuild (datasets → charts → dashboard)

Do steps **in order**. Skip optional rows if you run out of time. **Minimum viable:** Phases 1–2 (first 4 datasets) + Phase 4 (charts 1–5) + Phase 5.

---

## 0) Before you open Superset (2 min)

1. Postgres `**finance`** database exists and has data: `SELECT COUNT(*) FROM invoices;` → not zero.
2. Views exist: run `[db/schema.sql](../db/schema.sql)` on `finance` if `v_monthly_revenue_total` is missing.
3. Know your connection string:
  - **Superset on your PC, Postgres on same PC:** use `postgresql://USER:PASSWORD@127.0.0.1:PORT/finance` (same as `.env` `DATABASE_URL`; often PORT `5432`; use `**finance`** at the end).
  - **Superset in Docker, Postgres on host:** use host `**host.docker.internal`** (Windows/Mac) or your LAN IP instead of `127.0.0.1`, same port you mapped (e.g. `5432`).
4. **Do not** add `?TimeZone=...` to the URI if it ever caused errors.

---

## Phase 1 — Register the database (3 min)


| Step | Where to click                                           | What to do                                                                                                                             |
| ---- | -------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| 1.1  | Top menu: **Settings** (gear) → **Database connections** | Click **+ Database**.                                                                                                                  |
| 1.2  | **Connect a database**                                   | Choose **PostgreSQL** (or generic SQLAlchemy if shown).                                                                                |
| 1.3  | **SQLAlchemy URI**                                       | Paste: `postgresql://postgres:YOUR_PASSWORD@HOST:5432/finance` (replace `YOUR_PASSWORD`, `HOST`; database name **must** be `finance`). |
| 1.4  | Bottom                                                   | Click **Test connection**. Must succeed.                                                                                               |
| 1.5  |                                                          | Click **Connect** / **Finish** / **Save** (exact button name depends on version).                                                      |


---

## Phase 2 — Create datasets (10 min)

Path every time: top menu **Data** → **Datasets** → blue **+ Dataset** button.

For **each** row below:

1. **Database** = the connection you just created (pick the one that points at `finance`).
2. **Schema** = `**public`**.
3. **Table** = value in the **Table** column below.
4. Click **Add** / **Create** (creates dataset `public.<table>`).


| Order | Table (physical)          | Purpose                            |
| ----- | ------------------------- | ---------------------------------- |
| 1     | `invoices`                | Detail (optional for first 45 min) |
| 2     | `v_monthly_revenue_total` | **Required** for chart 1           |
| 3     | `v_monthly_revenue`       | **Required** for charts 4–5        |
| 4     | `v_client_revenue`        | **Required** for charts 2–3        |
| 5     | `v_bu_revenue`            | Optional                           |
| 6     | `v_payment_status`        | Optional                           |
| 7     | `v_manager_performance`   | Optional                           |


**If you are short on time:** create only rows **2, 3, 4** (skip `invoices` and 5–7 until later).

---

## Phase 3 — Sync dataset metadata (3 min)

1. **Data** → **Datasets**.
2. Open dataset `**v_monthly_revenue_total`** (click name).
3. Top right **⋮** (three dots) → **Edit dataset**.
4. Tab **Columns** → button **Sync columns from source** (or **Refresh** / similar). **Save**.
5. Repeat for `**v_monthly_revenue`**, `**v_client_revenue**`, and any other dataset you added.
6. On datasets that have `**period_date**`: in **Edit dataset** → **Columns**, click `**period_date`** → set **Type** to **DATETIME** / **Temporal** if it is wrong → **Save**.

---

## Phase 4 — Create charts (18 min)

Path every time: **Charts** → **+ Chart** (top right).

### Chart 1 — Total revenue by month


| Step | Action                                                                                                                   |
| ---- | ------------------------------------------------------------------------------------------------------------------------ |
| C1.1 | **Choose a dataset** → select `**v_monthly_revenue_total`**. **Create new chart**.                                       |
| C1.2 | **Visualization type** → **Line Chart** (or **Time-series Line**).                                                       |
| C1.3 | **Time** / **X-axis** → drag `**period_date`** here (or select from dropdown).                                           |
| C1.4 | **Metric** → **Add metric** → **Simple** → Column `**total_amount`**, Aggregate **SUM** → Save.                          |
| C1.5 | **Dimensions / Breakdowns** → leave **empty**.                                                                           |
| C1.6 | Click **Update chart** (or **Run**). Check preview shows a line.                                                         |
| C1.7 | Click **Save** → **Chart name:** `Total revenue by month` → **Save** → **Save & go to chart list** (or stay in Explore). |


### Chart 2 — Revenue by client (bar)


| Step | Action                                                      |
| ---- | ----------------------------------------------------------- |
| C2.1 | **+ Chart** → dataset `**v_client_revenue`**.               |
| C2.2 | Viz → **Bar Chart**.                                        |
| C2.3 | **X-axis** → `**account`**.                                 |
| C2.4 | **Dimensions** → **do not** add `account` again.            |
| C2.5 | **Metric** → **SUM(total_amount)**.                         |
| C2.6 | **Filters** section (chart) → **no filters**.               |
| C2.7 | **Update chart** → **Save** → name `**Revenue by client`**. |


### Chart 3 — Client trend (line)


| Step | Action                                                                            |
| ---- | --------------------------------------------------------------------------------- |
| C3.1 | **+ Chart** → dataset `**v_client_revenue`**.                                     |
| C3.2 | Viz → **Line Chart**.                                                             |
| C3.3 | **X-axis / Time** → `**period_date`**.                                            |
| C3.4 | **Metric** → **SUM(total_amount)**.                                               |
| C3.5 | **Dimensions** → optional `**entity`** (two lines). **Do not** add `**account`**. |
| C3.6 | **Update** → **Save** → name `**Client revenue trend`**.                          |


### Chart 4 — Entity stacked by month


| Step | Action                                                                      |
| ---- | --------------------------------------------------------------------------- |
| C4.1 | **+ Chart** → dataset `**v_monthly_revenue`**.                              |
| C4.2 | Viz → **Bar Chart** → enable **Stacked** (in **Customize** or bar options). |
| C4.3 | **X-axis** → `**period_date`**.                                             |
| C4.4 | **Dimensions** or **Breakdowns** → `**entity`**.                            |
| C4.5 | **Metric** → **SUM(total_amount)**.                                         |
| C4.6 | **Update** → **Save** → name `**Revenue by entity per month`**.             |


### Chart 5 — Single entity trend


| Step | Action                                                   |
| ---- | -------------------------------------------------------- |
| C5.1 | **+ Chart** → dataset `**v_monthly_revenue`**.           |
| C5.2 | Viz → **Line Chart**.                                    |
| C5.3 | **X-axis** → `**period_date`**.                          |
| C5.4 | **Metric** → **SUM(total_amount)**.                      |
| C5.5 | **Dimensions** → **empty**.                              |
| C5.6 | **Update** → **Save** → name `**Entity revenue trend`**. |


---

## Phase 5 — Dashboard + filters (9 min)


| Step  | Action                                                                                                                                                                                                                                                          |
| ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| D5.1  | Top menu **Dashboards** → **+ Dashboard**.                                                                                                                                                                                                                      |
| D5.2  | **Title:** `Finance revenue` → **Save**.                                                                                                                                                                                                                        |
| D5.3  | Click **Edit dashboard** (pencil icon).                                                                                                                                                                                                                         |
| D5.4  | **Layout elements** → **+** (or drag row) → **Charts** tab → add each saved chart: `**Total revenue by month`**, `**Revenue by client**`, `**Client revenue trend**`, `**Revenue by entity per month**`, `**Entity revenue trend**`. Resize/layout as you like. |
| D5.5  | **+** → add **Filter** / **Native filter** (name varies: **Filter** component).                                                                                                                                                                                 |
| D5.6  | Create filter **Year** → field `**year_inv`** → dataset `**v_client_revenue**` → scope to charts that use **Client revenue** (at least **Revenue by client**).                                                                                                  |
| D5.7  | Create filter **Month** → field `**month_inv`** → same dataset → scope mainly to `**Revenue by client**` (bar chart).                                                                                                                                           |
| D5.8  | Create filter **Client** → field `**account`** → dataset `**v_client_revenue**` → scope only to `**Client revenue trend**`.                                                                                                                                     |
| D5.9  | Create filter **Entity** → field `**entity`** → dataset `**v_monthly_revenue**` → scope only to `**Entity revenue trend**`.                                                                                                                                     |
| D5.10 | **Save** dashboard (top right).                                                                                                                                                                                                                                 |
| D5.11 | Click **Exit edit** / **Done**.                                                                                                                                                                                                                                 |


---

## If something breaks (fast fixes)


| Symptom                                 | Fix                                                                                                           |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| **Test connection failed**              | Wrong host (Docker vs localhost), wrong password, DB name not `finance`, Postgres not listening on that port. |
| **Empty chart**                         | No metric; add **SUM(total_amount)**. Wrong dataset.                                                          |
| **DB engine error on bar chart**        | Open chart → **Data** tab → remove all **Filters**. Use dashboard Native filters only.                        |
| **Duplicate column / duplicate metric** | Remove duplicate `**account`** or `**month_inv**` from Dimensions; keep only on X-axis.                       |


---

## Time budget (approx.)


| Phase     | Minutes |
| --------- | ------- |
| 0 + 1     | 5       |
| 2 + 3     | 13      |
| 4         | 18      |
| 5         | 9       |
| **Total** | **~45** |


Longer doc (extra charts, RAG-aligned list): [SUPERSET-DATASETS-AND-RAG.md](./SUPERSET-DATASETS-AND-RAG.md).