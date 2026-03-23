#!/bin/bash
set -e
# Create both DBs (idempotent: one is always the default from POSTGRES_DB, the other we create)
psql -v ON_ERROR_STOP=0 -c "CREATE DATABASE superset;" || true
psql -v ON_ERROR_STOP=0 -c "CREATE DATABASE finance;" || true
