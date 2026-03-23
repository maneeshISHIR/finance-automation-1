"""Read Excel Sheet1, validate required columns, return raw DataFrame."""

import logging
from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = [
    "Y - Inv.",
    "M - Inv.",
    "Invoice Date",
    "Actual Invoice Date",
    "Accounts",
    "Inv. #",
    "$$",
    "Entity",
    "Status",
    "BU",
    "Due On ",
    "NET $$",
    "M - Rev.",
    "Y - Rev.",
    "Paid On",
    "Paid In",
    "Late",
]

logger = logging.getLogger(__name__)


def extract(file_path: str) -> pd.DataFrame:
    """Load first sheet of Excel; validate columns; return raw DataFrame."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"ETL input file not found: {file_path}")
    df = pd.read_excel(path, sheet_name=0)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(
            f"Missing required columns in {file_path}: {missing}. "
            f"Found columns: {list(df.columns)}"
        )
    logger.info("Extracted %s rows from %s", len(df), file_path)
    return df
