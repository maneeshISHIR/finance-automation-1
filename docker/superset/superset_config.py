"""Superset runtime config for local Docker setup."""

import os

# Force metadata DB away from SQLite so dashboards/charts persist.
SQLALCHEMY_DATABASE_URI = os.getenv(
    "SUPERSET_METADATA_DB_URI",
    "postgresql+psycopg2://postgres:postgres@db:5432/superset",
)

# Keep existing env-based secret, with local fallback.
SECRET_KEY = os.getenv("SUPERSET_SECRET_KEY", "poc-change-me")

