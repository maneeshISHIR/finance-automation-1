"""Read-only finance snapshot + AI analyst Markdown report.

Runs fixed SELECT statements inside read-only transactions only.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

from openai import OpenAI
from tabulate import tabulate

from rag.config import LLM_MODEL, OPENAI_API_KEY, validate as validate_config
from rag.prompts import build_report_prompt
from rag.query import execute_select_readonly

logger = logging.getLogger(__name__)

# Fixed analytics snapshots — SELECT only; relations must stay in _ALLOWED_RELATIONS.
_REPORT_QUERIES: list[tuple[str, str]] = [
    (
        "Dataset snapshot",
        """
        SELECT
            COUNT(*) AS invoice_lines,
            COUNT(DISTINCT account) AS distinct_clients,
            MIN(invoice_date) AS earliest_invoice_date,
            MAX(invoice_date) AS latest_invoice_date
        FROM invoices
        """,
    ),
    (
        "Monthly revenue (totals — all entities)",
        """
        SELECT year_inv, month_inv, period_date, total_amount, row_count
        FROM v_monthly_revenue_total
        ORDER BY period_date DESC NULLS LAST
        LIMIT 36
        """,
    ),
    (
        "Monthly revenue by entity (recent rows)",
        """
        SELECT year_inv, month_inv, period_date, entity, total_amount, row_count
        FROM v_monthly_revenue
        ORDER BY period_date DESC NULLS LAST, entity
        LIMIT 72
        """,
    ),
    (
        "Top clients by revenue (rolled up)",
        """
        SELECT account, SUM(total_amount) AS revenue, SUM(row_count) AS line_items
        FROM v_client_revenue
        WHERE account IS NOT NULL AND btrim(account) <> ''
        GROUP BY account
        ORDER BY revenue DESC
        LIMIT 20
        """,
    ),
    (
        "Business units by revenue",
        """
        SELECT bu, SUM(total_amount) AS revenue, SUM(row_count) AS line_items
        FROM v_bu_revenue
        WHERE bu IS NOT NULL AND btrim(bu) <> ''
        GROUP BY bu
        ORDER BY revenue DESC
        LIMIT 20
        """,
    ),
    (
        "Payment status summary",
        """
        SELECT status, SUM(total_amount) AS total_amount, SUM(row_count) AS line_items
        FROM v_payment_status
        GROUP BY status
        ORDER BY total_amount DESC NULLS LAST
        """,
    ),
    (
        "Account managers by revenue (rolled up)",
        """
        SELECT am, SUM(total_amount) AS revenue, SUM(row_count) AS line_items
        FROM v_manager_performance
        WHERE am IS NOT NULL AND btrim(am) <> ''
        GROUP BY am
        ORDER BY revenue DESC
        LIMIT 15
        """,
    ),
]


def _section_to_markdown(title: str, columns: list[str], rows: list[tuple]) -> str:
    body = "(no rows)\n" if not rows else tabulate(rows, headers=columns, tablefmt="github")
    return f"### {title}\n\n{body}\n"


def collect_data_sections() -> tuple[str, list[tuple[str, str, list[str], list[tuple]]]]:
    """
    Run all report queries read-only. Returns (markdown_blob_for_llm, raw_sections_for_appendix).
    """
    chunks: list[str] = []
    appendix: list[tuple[str, str, list[str], list[tuple]]] = []
    for title, sql in _REPORT_QUERIES:
        columns, rows, err = execute_select_readonly(sql)
        if err:
            logger.warning("Report query %s failed: %s", title, err)
            chunks.append(f"### {title}\n\nError: {err}\n")
            appendix.append((title, sql, [], []))
            continue
        chunks.append(_section_to_markdown(title, columns, rows))
        appendix.append((title, sql.strip(), columns, rows))
    return "\n".join(chunks), appendix


def build_analyst_report_md() -> str:
    """Return full Markdown document (AI analysis + appendix)."""
    validate_config()
    data_sections, appendix = collect_data_sections()
    prompt = build_report_prompt(data_sections)

    client = OpenAI(api_key=OPENAI_API_KEY)
    resp = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {
                "role": "system",
                "content": "You output Markdown only. Follow the user instructions exactly.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
    )
    ai_body = (resp.choices[0].message.content or "").strip()
    if not ai_body:
        ai_body = "_No analysis generated._"

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Finance analytical report (AI-assisted)",
        "",
        f"_Generated: {now}. **Read-only** snapshot from configured `finance` database. Numbers in the analyst section must match the appendix._",
        "",
        "---",
        "",
        ai_body,
        "",
        "---",
        "",
        "## Appendix: extracted figures (ground truth)",
        "",
        "The following tables were supplied to the model.",
        "",
    ]
    for title, sql, columns, rows in appendix:
        lines.append(f"### {title}")
        lines.append("")
        lines.append("```sql")
        lines.append(sql)
        lines.append("```")
        lines.append("")
        if rows and columns:
            lines.append(tabulate(rows, headers=columns, tablefmt="github"))
        else:
            lines.append("(no rows)")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def write_report(path: Path) -> Path:
    """Generate report and write to ``path``. Creates parent directories."""
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    md = build_analyst_report_md()
    path.write_text(md, encoding="utf-8")
    logger.info("Wrote report: %s", path)
    return path
