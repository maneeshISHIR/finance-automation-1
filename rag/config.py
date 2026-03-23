"""RAG layer config: DB connection and LLM settings from .env."""

import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"


def validate():
    """Raise RuntimeError with a clear message if required config is missing."""
    if not DATABASE_URL:
        raise RuntimeError(
            "RAG requires DATABASE_URL in .env (e.g. postgresql://postgres:postgres@localhost:5432/finance)"
        )
    if not OPENAI_API_KEY:
        raise RuntimeError("RAG requires OPENAI_API_KEY in .env")
