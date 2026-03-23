# TASK-002: ETL Pipeline — Excel → Supabase

## Stage
**MVP** — must be runnable by a non-technical user; resilient to dirty data.

## Objective
Build a Python ETL pipeline that reads the invoice Excel file, normalises the data, and upserts it into the Supabase `invoices` table. Must be idempotent (safe to re-run).

## Deliverables
Modules under `etl/`:

| File | Responsibility |
| :--- | :--- |
| `etl/config.py` | Load all settings from `.env` (file path, Supabase URL/keys, log level) |
| `etl/extract.py` | Read Excel `Sheet1`, validate required columns exist, return raw DataFrame |
| `etl/transform.py` | Normalise all columns per rules below; add `row_hash` per row (see Upsert Strategy); return clean DataFrame |
| `etl/load.py` | Upsert clean DataFrame rows to Supabase `invoices` table on `row_hash`; log counts |
| `etl/run.py` | Entry point: `python -m etl.run` — orchestrates extract → transform → load |

All dependencies are already declared in `requirements.txt` at the project root. Install with `pip install -r requirements.txt` inside the project venv.

## Transform Rules
- `M - Inv.` / `M - Rev.`: normalise to full month name (e.g. `"feb"`, `2.0`, `"February"` → `"February"`).
- `BU`: normalise variants to canonical values:
  - `"Staffing Non Tech"`, `"Non Tech"`, `"Staff: Non Tech"`, `"Staffing - Non Tech"` → `"Staffing Non Tech"`
  - `"STAFFING ENTRP"` → `"Staffing Enterprise"`
- `$$`, `NET $$`, `Hosting`, `Media`, `Out-of-Pocket`, `PayPal Fee`: coerce to float; nulls → `0.0`.
- `Invoice Date`, `Actual Invoice Date`, `Due On`, `Paid On`: coerce to `date`; invalid → `None`.
- `Late`, `Paid In`: coerce to int; nulls → `None`.
- Strip leading/trailing whitespace from all string columns.
- Drop rows where both `Inv. #` and `$$` are null (empty trailing rows).

## Upsert Strategy (no duplicates on re-runs)
- **Row hash:** After transform, compute a deterministic hash per row so the same logical row always gets the same hash. Use **canonical serialisation** (e.g. JSON with sorted keys of the normalised row) then `hashlib.sha256(...).hexdigest()`. Add as column `row_hash` to the DataFrame.
- **Conflict key:** `row_hash` (UNIQUE in DB). `INSERT ... ON CONFLICT (row_hash) DO UPDATE SET ...` — same file re-run ⇒ same hashes ⇒ all updates, 0 new rows; new/changed row ⇒ new hash ⇒ insert.
- **Critical:** Hash only the **transformed** row (after normalisation), so formatting changes in Excel don’t create different hashes for the same data.
- Log: rows extracted, rows after transform, rows inserted, rows updated.

## Acceptance Criteria
- `python -m etl.run` with a valid `.env` and the Feb 26 file loads 98 rows with no errors.
- Re-running produces 0 new inserts and 98 updates (idempotent).
- Missing or extra columns in source produce a clear error message, not a stack trace.

## References
- `REFERENCES/architecture.md` → ETL section, Database Schema column mapping
- `TASK-001` must be complete (schema must exist in Supabase) before this task can be verified end-to-end.
