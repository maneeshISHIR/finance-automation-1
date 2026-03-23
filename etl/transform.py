"""Normalise columns, add row_hash; return clean DataFrame with DB column names."""

import hashlib
import json
import logging
from datetime import date

import pandas as pd

logger = logging.getLogger(__name__)

# Excel column -> DB column
COLUMN_MAP = {
    "Y - Inv.": "year_inv",
    "M - Inv.": "month_inv",
    "Invoice Date": "invoice_date",
    "Actual Invoice Date": "actual_invoice_date",
    "Practice Area": "practice_area",
    "Service Lines": "service_line",
    "Revenue Type": "revenue_type",
    "Accounts": "account",
    "Project": "project",
    "Period": "period",
    "Milestone": "milestone",
    "AM": "am",
    "BU": "bu",
    "Practice": "practice",
    "Type": "type",
    "Inv. #": "inv_number",
    "$$": "amount",
    "Net": "net_days",
    "Due On ": "due_on",
    "Late": "late_days",
    "Status": "status",
    "Payment Mode": "payment_mode",
    "Entity": "entity",
    "PM": "pm",
    "Category": "category",
    "Y - Rev.": "year_rev",
    "M - Rev.": "month_rev",
    "Paid On": "paid_on",
    "Paid In": "paid_in",
    "NET $$": "net_amount",
    "Hosting": "hosting",
    "Media": "media",
    "Out-of-Pocket ": "out_of_pocket",
    "PayPal Fee": "paypal_fee",
    "Remarks": "remarks",
}

BU_NORMALISE = {
    "Staffing Non Tech": "Staffing Non Tech",
    "Non Tech": "Staffing Non Tech",
    "Staff: Non Tech": "Staffing Non Tech",
    "Staffing - Non Tech": "Staffing Non Tech",
    "STAFFING ENTRP": "Staffing Enterprise",
    "TECH": "TECH",
    "Finance": "Finance",
}


def _normalise_month(value) -> str:
    if pd.isna(value):
        return ""
    if isinstance(value, (int, float)):
        try:
            n = int(value)
            if 1 <= n <= 12:
                return date(2000, n, 1).strftime("%B")
        except (ValueError, TypeError):
            pass
        return ""
    s = str(value).strip().lower()
    if not s:
        return ""
    months = [
        "january", "february", "march", "april", "may", "june",
        "july", "august", "september", "october", "november", "december",
    ]
    for i, m in enumerate(months):
        if m.startswith(s) or s in m or s == m[:3]:
            return date(2000, i + 1, 1).strftime("%B")
    return s.title() if len(s) <= 3 else s


def transform(df: pd.DataFrame) -> pd.DataFrame:
    """Normalise and map to DB columns; add row_hash. Drops rows where Inv.# and $$ are both null."""
    # Drop empty trailing rows
    inv_col = "Inv. #"
    amount_col = "$$"
    mask = df[inv_col].notna() | df[amount_col].notna()
    df = df.loc[mask].copy()

    # Normalise months
    if "M - Inv." in df.columns:
        df["M - Inv."] = df["M - Inv."].apply(_normalise_month)
    if "M - Rev." in df.columns:
        df["M - Rev."] = df["M - Rev."].apply(_normalise_month)

    # BU normalise
    if "BU" in df.columns:
        df["BU"] = df["BU"].map(BU_NORMALISE).fillna(df["BU"]).astype(str).str.strip()

    # Numerics
    for col, default in [
        (amount_col, 0.0),
        ("NET $$", 0.0),
        ("Hosting", 0.0),
        ("Media", 0.0),
        ("Out-of-Pocket ", 0.0),
        ("PayPal Fee", 0.0),
        ("Net", None),
        ("Late", None),
        ("Paid In", None),
    ]:
        if col not in df.columns:
            continue
        if default is not None:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(default)
        else:
            df[col] = pd.to_numeric(df[col], errors="coerce").replace({0: None})

    # Dates
    for col in ["Invoice Date", "Actual Invoice Date", "Due On ", "Paid On"]:
        if col not in df.columns:
            continue
        df[col] = pd.to_datetime(df[col], errors="coerce").dt.date

    # Strip strings (only columns we map)
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].astype(str).str.strip().replace({"nan": "", "None": ""})

    # Map to DB columns and select
    out = pd.DataFrame()
    for excel_col, db_col in COLUMN_MAP.items():
        if excel_col in df.columns:
            out[db_col] = df[excel_col].values

    # Smallints
    for col in ("year_inv", "year_rev", "net_days", "late_days", "paid_in"):
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce").astype("Int64")

    # Row hash: canonical JSON of row (sorted keys), then sha256
    def _row_hash(row):
        d = {}
        for k in sorted(row.index):
            v = row[k]
            if pd.isna(v) or v is None or v == "":
                d[k] = None
            elif isinstance(v, (int, float)):
                d[k] = v if not pd.isna(v) else None
            else:
                d[k] = str(v)
        return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()

    out["row_hash"] = out.apply(_row_hash, axis=1)
    logger.info("Transformed to %s rows with row_hash", len(out))
    return out
