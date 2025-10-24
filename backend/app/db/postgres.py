
# app/db/postgres.py
import os
import psycopg
from psycopg_pool import ConnectionPool
from dotenv import load_dotenv
from typing import Optional

load_dotenv()

PGHOST = os.getenv("PGHOST", "localhost")
PGPORT = int(os.getenv("PGPORT", "5432"))
PGDATABASE = os.getenv("PGDATABASE", "postgres")
PGUSER = os.getenv("PGUSER", "postgres")
PGPASSWORD = os.getenv("PGPASSWORD", "")
PGPOOL_MIN = int(os.getenv("PGPOOL_MIN", "1"))
PGPOOL_MAX = int(os.getenv("PGPOOL_MAX", "10"))

_dsn = f"host={PGHOST} port={PGPORT} dbname={PGDATABASE} user={PGUSER} password={PGPASSWORD}"

_pool: Optional[ConnectionPool] = None

def get_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            _dsn,
            min_size=PGPOOL_MIN,
            max_size=PGPOOL_MAX,
            kwargs={"autocommit": True},
        )
    return _pool

def get_conn():
    """Borrow a sync connection from the pool."""
    return get_pool().getconn()

def put_conn(conn):
    """Return the connection to the pool."""
    get_pool().putconn(conn)
