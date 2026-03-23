#!/usr/bin/env bash
# Generate AI analyst Markdown report from finance DB (read-only queries only).
# Usage:
#   ./shell-files/generate-finance-ai-report.sh
#   ./shell-files/generate-finance-ai-report.sh reports/my_report.md
# Requires: .venv, .env with DATABASE_URL + OPENAI_API_KEY
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -f .venv/bin/python ]; then
  echo "Create venv: python -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
  exit 1
fi

OUT="${1:-reports/finance_ai_report_$(date +%Y%m%d_%H%M).md}"
mkdir -p "$(dirname "$OUT")"
.venv/bin/python -m rag.cli report --out "$OUT"
echo "Report written: $OUT"
