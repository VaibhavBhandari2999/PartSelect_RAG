# app/repos/products_repo.py
from typing import Optional, List, Dict, Any
from app.db.postgres import get_conn, put_conn

PRODUCT_COLUMNS = """
ps_num, mp_num, name, manufacturer, manufactured_for, price, availability,
description, installation_complexity, installation_time, main_image, video_url,
rating_value, rating_count, appliance, product_url
"""

def fetch_one_product_by_ps(ps_num: str) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    try:
        with conn.cursor(row_factory=dict_row) as cur:  # psycopg >=3
            cur.execute(f"SELECT {PRODUCT_COLUMNS} FROM products WHERE ps_num = %s", (ps_num,))
            row = cur.fetchone()
            return dict(row) if row else None
    finally:
        put_conn(conn)

def fetch_one_product_by_mpn(mp_num: str) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    try:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(f"SELECT {PRODUCT_COLUMNS} FROM products WHERE mp_num = %s", (mp_num,))
            row = cur.fetchone()
            return dict(row) if row else None
    finally:
        put_conn(conn)

def fetch_models_for_ps(ps_num: str) -> List[Dict[str, Any]]:
    conn = get_conn()
    try:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT m.brand, m.model_number
                FROM product_model_compat pc
                JOIN models m ON m.id = pc.model_id
                WHERE pc.ps_num = %s
                ORDER BY m.brand, m.model_number
                """,
                (ps_num,),
            )
            return [dict(r) for r in cur.fetchall()]
    finally:
        put_conn(conn)

def search_products(
    appliance: Optional[str],
    manufacturer: Optional[str],
    keywords: Optional[str],
    max_price: Optional[float],
    sort_by: Optional[str],
    limit: int = 5,
) -> List[Dict[str, Any]]:
    clauses, params = [], []

    if appliance:
        clauses.append("appliance = %s")
        params.append(appliance)
    if manufacturer:
        clauses.append("manufacturer = %s")
        params.append(manufacturer)
    if keywords:
        clauses.append("(name ILIKE %s OR description ILIKE %s)")
        like = f"%{keywords}%"
        params.extend([like, like])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    order_sql = ""
    if sort_by == "price":
        order_sql = "ORDER BY NULLIF(regexp_replace(price, '[^0-9\\.]', '', 'g'), '')::float ASC NULLS LAST"
    elif sort_by == "rating":
        order_sql = "ORDER BY rating_value DESC NULLS LAST, rating_count DESC NULLS LAST"

    sql = f"""
        SELECT ps_num, name, price, availability, rating_value, rating_count,
               appliance, manufacturer
        FROM products
        {where_sql}
        {order_sql}
        LIMIT {limit}
    """

    conn = get_conn()
    try:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(sql, tuple(params))
            results = [dict(r) for r in cur.fetchall()]

        if max_price is not None:
            import re
            def parse_price(s: Optional[str]) -> Optional[float]:
                if not s: return None
                m = re.search(r"(\d+(?:\.\d{1,2})?)", s.replace(",", ""))
                return float(m.group(1)) if m else None
            results = [r for r in results if (p := parse_price(r.get("price"))) is not None and p <= max_price]

        return results
    finally:
        put_conn(conn)

def fetch_many_by_ps(ps_nums: List[str]) -> List[Dict[str, Any]]:
    if not ps_nums:
        return []
    conn = get_conn()
    try:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                f"SELECT {PRODUCT_COLUMNS} FROM products WHERE ps_num = ANY(%s)",
                (ps_nums,),
            )
            return [dict(r) for r in cur.fetchall()]
    finally:
        put_conn(conn)

# psycopg v3 dict row factory
from psycopg.rows import dict_row
