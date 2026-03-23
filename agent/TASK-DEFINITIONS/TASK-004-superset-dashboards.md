# TASK-004: Superset Dashboards

## Stage
**MVP** — functional, clearly labelled dashboards; aesthetics secondary to correctness.

## Objective
Build 4 dashboards in Apache Superset using the analytical views created in TASK-001. Each dashboard must support interactive filtering by entity (INC / BMC), year, and month.

## Deliverables

### Dashboard 1: Revenue Overview
**Dataset:** `v_monthly_revenue`

| Chart | Type | Dimensions | Metric |
| :--- | :--- | :--- | :--- |
| Monthly Revenue Bar | Bar (grouped) | `month_inv` (x-axis), `entity` (series) | `SUM(amount)` |
| Cumulative Revenue Line | Line | `invoice_date` (x-axis), `entity` (series) | running `SUM(amount)` |
| KPI — Total Invoiced | Big Number | — | `SUM(amount)` |
| KPI — Total Collected | Big Number | — | `SUM(amount)` WHERE `status = 'Closed'` |

Filters: Year, Month, Entity.

---

### Dashboard 2: Client Analysis
**Dataset:** `v_client_revenue`

| Chart | Type | Dimensions | Metric |
| :--- | :--- | :--- | :--- |
| Top Clients Bar | Horizontal Bar | `account` | `SUM(amount)` DESC |
| Client Revenue Over Time | Line (multi-series) | `month_inv` (x), `account` (series) | `SUM(amount)` |
| Client Detail Table | Table | `account`, `month_inv`, `entity` | `SUM(amount)`, `COUNT(*)` |

Filters: Year, Month, Entity, Account (multi-select).

---

### Dashboard 3: Division & Entity Breakdown
**Dataset:** `v_bu_revenue`

| Chart | Type | Dimensions | Metric |
| :--- | :--- | :--- | :--- |
| Revenue by BU | Stacked Bar | `month_inv` (x), `bu` (stack) | `SUM(amount)` |
| Entity Split | Pie / Donut | `entity` | `SUM(amount)` |
| BU × Entity Heatmap | Pivot Table | rows=`bu`, cols=`entity` | `SUM(amount)` |

Filters: Year, Month, Entity, BU.

---

### Dashboard 4: Collections Health
**Dataset:** `v_payment_status`

| Chart | Type | Dimensions | Metric |
| :--- | :--- | :--- | :--- |
| Status Breakdown | Pie | `status` | `COUNT(*)` |
| Payment Lag Distribution | Histogram | `paid_in` buckets | `COUNT(*)` |
| Overdue Invoices Table | Table | `account`, `inv_number`, `due_on`, `late_days` | filtered WHERE `status = 'Invoiced'` AND `late_days > 0` |
| Avg Days to Payment | Big Number | — | `AVG(paid_in)` WHERE `status = 'Closed'` |

Filters: Year, Month, Entity, Status.

---

## Export Deliverable
Export all 4 dashboards as a Superset JSON export file: `deliverables/superset-dashboards.zip`. This allows one-click import into another Superset instance.

## Acceptance Criteria
- All charts render with real data (no empty states).
- Entity filter (INC / BMC) works on every dashboard.
- Correct totals on Revenue Overview match the ETL-loaded row sums.
- Dashboard export file imports cleanly on a fresh Superset instance.

## Pre-requisites
- TASK-003 complete (Superset running, Supabase connected, datasets registered).

## References
- `REFERENCES/architecture.md` → Superset Dashboards section
