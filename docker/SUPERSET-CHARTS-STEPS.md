# Superset: Three charts step-by-step

For a full **revenue dashboard** (month totals, client breakdown, client trend, entity stack & entity trend), see **[SUPERSET-FINANCE-DASHBOARD.md](./SUPERSET-FINANCE-DASHBOARD.md)**.

Use the **finance** database and datasets built from the views below. Column names in DB: `year_inv` (Y - Inv.), `month_inv` (M - Inv.), `entity` (Entity), `account` (Accounts), `total_amount` (sum of invoice amount).

---

## 1. Total of all invoices per month

**Goal:** One value or bar per month (Y - Inv. + M - Inv.).

### 1.1 Dataset (if not already created)
- **Data** → **Datasets** → **+ Dataset**
- Database: **finance** → Schema: **public** → Table: **v_monthly_revenue** → **Add**
- Name it e.g. **Monthly revenue**

### 1.2 Chart
- **Charts** → **+ Chart** → Dataset: **Monthly revenue** (v_monthly_revenue)
- Chart type: **Bar Chart** (or **Big Number with Trend** for a single total)
- **X-Axis:** set to **`month_inv`** only (this is your horizontal axis). Do not add `month_inv` again in Dimensions or you get a duplicate-label error.
- **Dimensions:** add **`year_inv`** only (so multiple years are grouped; leave `month_inv` only on X-Axis). If your UI has “X-Axis” as a separate control, use it for `month_inv` and put `year_inv` in Dimensions/Group by.
- **Metrics:** `SUM(total_amount)` (if not present, add: **+ Metric** → Aggregate: **Sum**, column: **total_amount**)
- **Time range:** optional (e.g. Last year) or leave default
- **Run** → **Save** chart (e.g. **Total invoices per month**)

---

## 2. Total of all invoices by Entity per month

**Goal:** Same months, broken down by Entity (e.g. INC / BMC).

### 2.1 Dataset
- Same dataset **Monthly revenue** (v_monthly_revenue) is enough.

### 2.2 Chart
- **Charts** → **+ Chart** → Dataset: **Monthly revenue**
- Chart type: **Bar Chart**
- **X-Axis:** set to **`month_inv`** only (and optionally `year_inv` if you have multiple years). Do not add `month_inv` again in Dimensions.
- **Dimensions:** **`entity`** (Group by / Series) — so bars are broken down by entity.
- **Metrics:** `SUM(total_amount)`
- **Run** → **Save** (e.g. **Invoices by Entity per month**)

---

## 3. Selectable months breakdown per client (Accounts)

**Goal:** Choose month(s), see total invoices per client (Accounts).

### 3.1 Dataset
- **Data** → **Datasets** → **+ Dataset**
- Database: **finance** → Schema: **public** → Table: **v_client_revenue** → **Add**
- Name it e.g. **Client revenue**

### 3.2 Chart
- **Charts** → **+ Chart** → Dataset: **Client revenue** (v_client_revenue)
- Chart type: **Bar Chart** (horizontal is handy) or **Table**
- **X-Axis:** set to **`account`** only (clients on the horizontal axis). Do not add `account` again in Dimensions or you get a duplicate-label error.
- **Dimensions:** leave empty for a simple per-client bar chart (X-Axis already has `account`). If you need a breakdown (e.g. by entity), add only that extra dimension here, not `account`.
- **Metrics:** `SUM(total_amount)` (if not present, add: **+ Metric** → Aggregate: **Sum**, column: **total_amount**)
- **Filters:** leave **empty** in the chart. Use the **dashboard** Native Filter for month (see 3.3). Chart-level filters on `month_inv` can trigger DB engine errors (e.g. Issue 1011) if the value is empty or the generated SQL is invalid.

### 3.3 Make months selectable on the dashboard
- **Dashboards** → open (or create) your dashboard → **Edit dashboard**
- Add a **Filter** component: **Components** (or **Filter**) → **Filter** (or **Filter box**)
- Configure the filter to apply to the Client chart’s dataset (**Client revenue**)
- Add **year_inv** and **month_inv** as filter columns (multi-select or single select)
- Scope the filter to the chart “breakdown per client”
- **Save** dashboard

Now when you change the selected month(s) in the filter, the “per client” chart updates.

#### If you get "DB engine Error" (e.g. Issue 1011) on this chart
1. **Remove the chart filter** — In the chart's **Data** tab, clear any **Filters** (e.g. the IN on `month_inv`). Click **Update chart**. The chart should load (all months, all clients).
2. **Sync the dataset** — **Data** → **Datasets** → open **Client revenue** → use **Sync columns from source** (or refresh metadata) so column types match the DB.
3. **Use only the dashboard filter** — Add the month dropdown via **Edit dashboard** → **Filter** (Native Filter) for **month_inv** and **year_inv**, scoped to the Client revenue dataset. Do not re-add a filter inside the chart.
4. **Filter values:** `month_inv` in the DB is full month names (e.g. `February`), not numbers. If you ever type a value, use that format.

---

## Quick reference

| What you want                         | Dataset          | X-Axis      | Dimensions   | Metric              |
|--------------------------------------|------------------|-------------|--------------|---------------------|
| Total per month                      | v_monthly_revenue| month_inv   | year_inv     | SUM(total_amount)   |
| Total by Entity per month            | v_monthly_revenue| month_inv   | entity       | SUM(total_amount)   |
| Per client (Accounts), select month  | v_client_revenue | account     | (none)       | SUM(total_amount) + dashboard filter on month_inv, year_inv |

Put all three charts on one dashboard and add the Filter (year_inv, month_inv) scoped to the client chart so “selectable months” works there.
