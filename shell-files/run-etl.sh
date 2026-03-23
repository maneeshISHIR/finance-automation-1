#!/usr/bin/env bash
# Re-run ETL: load Excel (from ETL_INPUT_PATH or default) into finance DB.
# Run from repo root or from this directory.
cd "$(dirname "$0")/.."
.venv/bin/python -m etl.run
