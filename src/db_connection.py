from pathlib import Path
import os

from dotenv import load_dotenv
import psycopg2
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _get_db_port(default: int = 5432) -> int:
    raw_port = os.getenv("DB_PORT")
    if raw_port is None:
        return default
    cleaned = raw_port.strip()
    if not cleaned or cleaned.lower() == "none":
        return default
    return int(cleaned)


def connect_db():
    user = (os.getenv("DB_USER") or "").strip()
    password = os.getenv("DB_PASSWORD") or ""
    host = (os.getenv("DB_HOST") or "localhost").strip()
    port = _get_db_port()
    dbname = (os.getenv("DB_NAME") or "").strip()

    url = URL.create(
        drivername="postgresql+psycopg2",
        username=user,
        password=password,
        host=host,
        port=port,
        database=dbname,
    )
    return create_engine(url)


def get_psycopg2_connection():
    return psycopg2.connect(
        user=(os.getenv("DB_USER") or "").strip(),
        password=os.getenv("DB_PASSWORD") or "",
        host=(os.getenv("DB_HOST") or "localhost").strip(),
        port=_get_db_port(),
        dbname=(os.getenv("DB_NAME") or "").strip(),
    )
