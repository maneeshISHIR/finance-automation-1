"""CLI: interactive Q&A, one-shot ask, or AI analyst report (read-only)."""

import argparse
import sys
from pathlib import Path

from tabulate import tabulate

from rag.config import validate
from rag.query import ask
from rag.report import write_report


def _run_repl() -> None:
    validate()
    print("RAG (finance DB). Ask a question in plain English. Type 'quit' to exit.\n")
    while True:
        try:
            question = input("Ask a question (or 'quit'): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            break
        if not question:
            continue
        if question.lower() in ("quit", "exit", "q"):
            print("Bye.")
            break

        result = ask(question, include_summary=True)

        if result.get("error"):
            print(result["error"])
            print()
            continue

        if result.get("answer"):
            print(result["answer"])
            print()
        if result.get("columns") and result.get("rows"):
            print(tabulate(result["rows"], headers=result["columns"], tablefmt="simple"))
        if result.get("sql"):
            print("\nSQL:", result["sql"])
        print()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Finance RAG: NL→SQL Q&A or read-only AI analyst report."
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("repl", help="Interactive Q&A")

    p_ask = sub.add_parser("ask", help="Single question then exit")
    p_ask.add_argument(
        "question",
        nargs=argparse.REMAINDER,
        help="Question words (e.g. ask total revenue for February 2026)",
    )

    p_report = sub.add_parser(
        "report",
        help="Generate Markdown analyst report (DB read-only)",
    )
    p_report.add_argument(
        "--out",
        "-o",
        required=True,
        help="Output .md path (e.g. reports/finance_report.md)",
    )

    args = parser.parse_args()

    if args.command == "ask":
        q = " ".join(args.question or []).strip()
        if not q:
            print("Usage: python -m rag.cli ask <your question>", file=sys.stderr)
            sys.exit(2)
        validate()
        result = ask(q, include_summary=True)
        if result.get("error"):
            print(result["error"], file=sys.stderr)
            sys.exit(1)
        if result.get("answer"):
            print(result["answer"])
        if result.get("columns") and result.get("rows"):
            print()
            print(tabulate(result["rows"], headers=result["columns"], tablefmt="simple"))
        if result.get("sql"):
            print("\nSQL:", result["sql"])
        return

    if args.command == "report":
        validate()
        out = write_report(Path(args.out))
        print(out)
        return

    if args.command == "repl":
        _run_repl()
        return

    # No subcommand: interactive REPL (backward compatible)
    _run_repl()


if __name__ == "__main__":
    main()
