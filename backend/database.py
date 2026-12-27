import os
from pathlib import Path
from threading import Timer

import duckdb

from dotenv import load_dotenv
from .sql_validator import validate

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
PATH = Path(os.getenv("TOMATO_DB_PATH") or ROOT / "database/tomato.duckdb").expanduser().resolve()
TIMEOUT = 12
LIMIT = 20


def connect():
    return duckdb.connect(
        str(PATH),
        read_only=True,
        config={
            "enable_external_access": "false",
            "autoinstall_known_extensions": "false",
            "autoload_known_extensions": "false",
            "threads": os.getenv("TOMATO_DB_THREADS", "2"),
            "memory_limit": os.getenv("TOMATO_DB_MEMORY", "768MB"),
            "max_temp_directory_size": "0B",
        },
    )


def run(query):
    sql = f"SELECT * FROM (\n{query.strip().rstrip(';')}\n) AS report LIMIT {LIMIT}"
    validate(sql)
    with connect() as conn:
        timer = Timer(TIMEOUT, conn.interrupt)
        timer.start()
        try:
            # Bind every referenced column before fetching results.
            conn.execute("EXPLAIN " + sql)
            if not timer.is_alive():
                raise TimeoutError()
            result = conn.execute(sql)
            rows = [dict(zip([d[0] for d in result.description], row)) for row in result.fetchall()]
        finally:
            timer.cancel()
            timer.join()
    return sql, rows


def catalog():
    with connect() as conn:
        first, last = conn.execute("SELECT min(date),max(date) FROM clean.calendar").fetchone()
        return first, last
