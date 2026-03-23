# TASK-005: RAG / Natural Language Query Layer

## Stage
**MVP** — functional CLI that answers financial questions in plain English using the live Supabase data.

## Objective
Build a text-to-SQL query layer so stakeholders can ask questions like:
- *"Which client had the highest revenue in February 2026?"*
- *"What is the total outstanding amount for BMC entity?"*
- *"Show me month-over-month revenue for INC."*

The LLM generates SQL from a schema-aware prompt; the SQL runs against Supabase; the result is returned as a formatted table.

## Deliverables

| File | Responsibility |
| :--- | :--- |
| `rag/schema_context.py` | Loads the DB schema + view definitions and formats them into a compact LLM prompt context |
| `rag/query.py` | `ask(question: str) -> str` — builds prompt, calls LLM, extracts SQL, executes on Supabase, returns result |
| `rag/cli.py` | Interactive REPL: `python -m rag.cli` — user types questions, results print as tables |
| `rag/prompts.py` | System prompt template for the text-to-SQL LLM call |

All dependencies are already declared in `requirements.txt` at the project root. Install with `pip install -r requirements.txt` inside the project venv.

## LLM Prompt Design
The system prompt must include:
1. A concise description of the domain ("Ishir invoice data").
2. The `invoices` table DDL (column names, types, descriptions).
3. The 5 view definitions (name + SELECT description).
4. Explicit instruction: return **only** a valid PostgreSQL SELECT statement, no explanation, no markdown fences.
5. Safety rule: `SELECT` only — reject any query containing `INSERT`, `UPDATE`, `DELETE`, `DROP`.

## Query Flow
```
User question
    → build prompt (schema context + question)
    → LLM returns SQL
    → validate: SELECT only, no destructive keywords
    → execute on Supabase via psycopg2
    → format result with tabulate
    → print to terminal
```

## Error Handling
- LLM returns non-SQL → print "Could not generate a valid query. Try rephrasing." and log the raw LLM output.
- SQL execution error → print the Postgres error message; do not crash the REPL.
- No rows returned → print "No data found for that query."

## Config
- `OPENAI_API_KEY` from `.env`.
- `LLM_MODEL` from `.env` (default: `gpt-4o-mini`).
- `DATABASE_URL` from `.env` (direct Supabase Postgres connection string).

## Acceptance Criteria
- `python -m rag.cli` starts without error.
- Correctly answers at least these 3 test questions against live data:
  1. "Total revenue for February 2026" → matches ETL-loaded sum.
  2. "Top 5 clients by invoiced amount" → returns a ranked table.
  3. "How much is outstanding (status Invoiced) for INC?" → correct filtered sum.
- Destructive SQL attempts are blocked with a clear message.

## Future Extension (out of scope for this task)
- pgvector semantic search over embedded invoice rows.
- Streamlit or web UI wrapper.
- Conversation memory (multi-turn).

## Pre-requisites
- TASK-001 complete (schema and views exist).
- TASK-002 complete (data loaded).
- OpenAI API key available.

## References
- `REFERENCES/architecture.md` → RAG / NL Query section
