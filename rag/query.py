"""NL → SQL via LLM; execute on Postgres; optional grounded summary."""

import logging
import re

import psycopg2
from openai import OpenAI
from tabulate import tabulate

from rag.config import DATABASE_URL, LLM_MODEL, OPENAI_API_KEY, validate as validate_config
from rag.prompts import build_summary_prompt, build_system_prompt
from rag.schema_context import get_schema_context

logger = logging.getLogger(__name__)

# Forbidden SQL keywords (case-insensitive)
_FORBIDDEN_SQL = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE|GRANT|REVOKE|EXECUTE|;\s*SELECT)\b",
    re.IGNORECASE,
)

# Allowed table/view names (lowercase)
_ALLOWED_RELATIONS = frozenset({
    "invoices",
    "v_monthly_revenue",
    "v_monthly_revenue_total",
    "v_client_revenue",
    "v_bu_revenue",
    "v_payment_status",
    "v_manager_performance",
})


def _extract_sql(raw: str) -> str:
    """Strip markdown code fence and whitespace from LLM output."""
    text = raw.strip()
    # Remove ```sql ... ``` or ``` ... ```
    match = re.search(r"```(?:sql)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if match:
        text = match.group(1)
    return text.strip()


def _validate_sql(sql: str) -> tuple[bool, str]:
    """
    Ensure the SQL is a single SELECT and has no forbidden keywords.
    Returns (ok, error_message).
    """
    upper = sql.upper().strip()
    if not upper.startswith("SELECT"):
        return False, "Only SELECT statements are allowed."
    if _FORBIDDEN_SQL.search(sql):
        return False, "Statement contains forbidden keywords (e.g. INSERT, UPDATE, DELETE, DROP)."
    # Optional: check that only allowed relations are referenced (simple heuristic)
    # Look for FROM and JOIN followed by identifiers
    from_match = re.findall(r"\bFROM\s+([a-z_][a-z0-9_]*)", sql, re.IGNORECASE)
    join_match = re.findall(r"\bJOIN\s+([a-z_][a-z0-9_]*)", sql, re.IGNORECASE)
    for name in from_match + join_match:
        if name.lower() not in _ALLOWED_RELATIONS:
            return False, f"Table or view '{name}' is not in the allowed set."
    return True, ""


def execute_select_readonly(sql: str) -> tuple[list[str], list[tuple], str | None]:
    """
    Run a single validated SELECT in a read-only session (no writes to the database).

    Uses PostgreSQL default_transaction_read_only plus psycopg2 readonly session
    for the report pipeline and any caller that must not mutate data.
    """
    stmt = sql.strip()
    ok, err = _validate_sql(stmt)
    if not ok:
        return [], [], err or "Invalid SQL"
    try:
        conn = psycopg2.connect(
            DATABASE_URL,
            options="-c default_transaction_read_only=on",
        )
        try:
            conn.set_session(readonly=True, autocommit=False)
            with conn.cursor() as cur:
                cur.execute(stmt)
                columns = [d[0] for d in cur.description] if cur.description else []
                rows = cur.fetchall()
            conn.commit()
            return columns, rows, None
        finally:
            conn.close()
    except Exception as e:
        return [], [], str(e)


def _result_to_table(columns: list[str], rows: list[tuple]) -> str:
    """Format result as a plain table string for the summary prompt."""
    if not columns:
        return "(no columns)"
    return tabulate(rows, headers=columns, tablefmt="simple")


def ask(question: str, include_summary: bool = True) -> dict:
    """
    Turn a natural language question into SQL, execute it, and optionally add a grounded NL summary.

    Returns a dict with:
      - columns: list of column names (if successful)
      - rows: list of row tuples (if successful)
      - sql: the executed SQL (if successful)
      - answer: short NL summary (if include_summary and successful)
      - error: message if something failed (LLM, validation, or execution)
    """
    validate_config()
    result = {"columns": [], "rows": [], "sql": "", "answer": None, "error": None}

    schema_context = get_schema_context()
    system_prompt = build_system_prompt(schema_context)

    try:
        client = OpenAI(api_key=OPENAI_API_KEY)
        resp = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question},
            ],
            temperature=0,
        )
    except Exception as e:
        result["error"] = f"LLM error: {e}"
        return result

    content = (resp.choices[0].message.content or "").strip()
    if not content:
        result["error"] = "Could not generate a valid query. Try rephrasing."
        return result

    sql = _extract_sql(content)
    ok, err = _validate_sql(sql)
    if not ok:
        logger.warning("SQL validation failed: %s. Raw: %s", err, content)
        result["error"] = err or "Could not generate a valid query. Try rephrasing."
        return result

    columns, rows, exec_err = execute_select_readonly(sql)
    if exec_err:
        result["error"] = exec_err
        return result

    result["columns"] = columns
    result["rows"] = rows
    result["sql"] = sql

    if not rows:
        result["answer"] = (
            "No rows returned for that query. "
            "Try an exact client name from the data (e.g. ask 'list all clients' first) or check the time range. "
            "See the SQL below for what was run."
        )
        return result

    if include_summary:
        try:
            result_table = _result_to_table(columns, rows)
            summary_prompt = build_summary_prompt(question, result_table)
            summary_resp = client.chat.completions.create(
                model=LLM_MODEL,
                messages=[{"role": "user", "content": summary_prompt}],
                temperature=0,
            )
            result["answer"] = (summary_resp.choices[0].message.content or "").strip()
        except Exception as e:
            logger.warning("Summary step failed: %s", e)
            result["answer"] = None  # CLI can still show the table

    return result
