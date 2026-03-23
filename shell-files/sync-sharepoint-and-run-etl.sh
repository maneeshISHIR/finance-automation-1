#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${REPO_ROOT}"

python -m etl.sharepoint_sync

shopt -s nullglob
files=(INPUTS/*.xlsx INPUTS/*.xlsm INPUTS/*.xls)

if [[ ${#files[@]} -eq 0 ]]; then
  echo "No Excel files in INPUTS after sync (folder may be empty or has no .xlsx/.xls/.xlsm). Skipping ETL."
  exit 0
fi

for f in "${files[@]}"; do
  echo "Running ETL for: ${f}"
  ETL_INPUT_PATH="${f}" python -m etl.run
done

echo "Done. Synced SharePoint files and processed ${#files[@]} file(s)."
