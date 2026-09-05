"""Configuração via variáveis de ambiente (.env)."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


IG_USERNAME: str = os.getenv("IG_USERNAME", "")
IG_SESSION_FILE: Path = BASE_DIR / os.getenv("IG_SESSION_FILE", "sessions/session")
DB_PATH: Path = BASE_DIR / os.getenv("DB_PATH", "tracker.db")
SCRAPE_LIMIT: int = int(os.getenv("SCRAPE_LIMIT", "200"))
CACHE_TTL_MINUTES: int = int(os.getenv("CACHE_TTL_MINUTES", "30"))
DEMO_MODE: bool = _bool(os.getenv("DEMO_MODE"), default=False)
