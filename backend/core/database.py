import os
from contextlib import contextmanager

import psycopg2
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))


def get_connection():
    if not os.getenv("DB_HOST"):
        raise RuntimeError("DB_HOST absent : vérifiez backend/.env")
    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASS"),
    )


@contextmanager
def transaction():
    """Curseur avec commit automatique, rollback en cas d'erreur."""
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cursor:
                yield cursor
    finally:
        conn.close()
