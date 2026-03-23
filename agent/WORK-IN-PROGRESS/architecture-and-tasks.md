# WIP: Architecture & Task Definitions

## Status
`COMPLETED`

## Progress

| Step | Status |
| :--- | :--- |
| Sampled Excel schema (10 rows, full column list) | Done |
| Confirmed dimension cardinalities (Entity, BU, Status) | Done |
| Authored `REFERENCES/architecture.md` | Done |
| Created TASK-001: Supabase Schema | Done |
| Created TASK-002: ETL Pipeline | Done |
| Created TASK-003: Superset Setup | Done |
| Created TASK-004: Superset Dashboards | Done |
| Created TASK-005: RAG / NL Query | Done |

## Key Facts Captured from Source
- **File**: `Invoice Sheet Feb 26.xlsx`, Sheet1, **98 rows**, 41 columns.
- **Entity values**: `INC`, `BMC`.
- **Status values**: `Closed`, `Invoiced`.
- **BU dirty values**: 6 variants for 2 canonical buckets — normalisation required in ETL.
- **Upsert key**: `(inv_number, invoice_date)` — `Inv. #` is not unique per row.

## Execution Order
```
TASK-001 → TASK-002 → TASK-003 → TASK-004 → TASK-005
```
Each task depends on the previous. TASK-001 has no dependencies (only needs a Supabase project + credentials).

## User Notes
*(Drop approvals, blockers, or priority changes here)*
