"""Entry point: extract → transform → load."""

import logging
import sys

from etl.config import ETL_INPUT_PATH, LOG_LEVEL
from etl.extract import extract
from etl.load import load
from etl.transform import transform

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    from etl.config import DATABASE_URL, SUPABASE_SERVICE_ROLE_KEY, SUPABASE_URL
    if not DATABASE_URL and not (SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY):
        logger.error(
            "Set DATABASE_URL (local Postgres, e.g. postgresql://postgres:postgres@localhost:5432/finance) "
            "or SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY. See .env.example and docker/README.md."
        )
        sys.exit(1)
    raw = extract(ETL_INPUT_PATH)
    clean = transform(raw)
    inserted, updated = load(clean)
    logger.info("Done. Rows extracted=%s, transformed=%s, upserted=%s", len(raw), len(clean), inserted + updated)
    print(f"ETL complete: {len(raw)} rows from file → {len(clean)} rows upserted.")


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as e:
        logger.error("%s", e)
        sys.exit(1)
    except ValueError as e:
        logger.error("%s", e)
        sys.exit(1)
    except KeyError as e:
        logger.error("Missing env: %s. Copy .env.example to .env and set Supabase credentials (db/README.md).", e)
        sys.exit(1)
