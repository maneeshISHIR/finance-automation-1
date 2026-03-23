#!/bin/bash
set -e
psql -v ON_ERROR_STOP=1 --dbname=finance -f /docker-entrypoint-initdb.d/schema.sql
