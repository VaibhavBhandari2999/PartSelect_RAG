# app/repos/compat_repo.py
from typing import List, Optional, Dict, Any, Tuple
from app.db.postgres import get_conn, put_conn

def _fetchall(cur) -> List[Dict[str, Any]]:
    cols = [c.name for c in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]

def resolve_ps_num(ps_or_mpn: str) -> Optional[str]:
    """
    Resolve an input that might be a PS number or an MPN (or a replaced code)
    to a canonical products.ps_num.
    """
    print("INSIDE RESOLVE_PS_NUM")
    if not ps_or_mpn:
        return None
    x = ps_or_mpn.strip().upper()

    conn = get_conn()
    try:
        with conn.cursor() as cur:
            # If already a PS code
            if x.startswith("PS"):
                cur.execute("SELECT ps_num FROM products WHERE ps_num = %s", (x,))
                r = cur.fetchone()
                if r:
                    return r[0]

            # Try direct MPN on products
            cur.execute("SELECT ps_num FROM products WHERE mp_num = %s OR mp_num = %s", (x, x.lower()))
            r = cur.fetchone()
            if r:
                return r[0]

            # Try product_replaces table (MPN or PS or OTHER)
            cur.execute("""
                SELECT ps_num
                FROM product_replaces
                WHERE replaced_code = %s
                   OR replaced_code = %s
            """, (x, x.lower()))
            r = cur.fetchone()
            if r:
                return r[0]

        return None
    finally:
        put_conn(conn)

def get_models_for_product(ps_num: str, limit: int = 200) -> List[Dict[str, Any]]:
    print("INSIDE GET_MODELS_FOR_PRODUCTS")
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT m.id, m.brand, m.model_number
                FROM product_model_compat pmc
                JOIN models m ON m.id = pmc.model_id
                WHERE pmc.ps_num = %s
                ORDER BY m.brand NULLS LAST, m.model_number
                LIMIT %s
            """, (ps_num, limit))
            return _fetchall(cur)
    finally:
        put_conn(conn)

def get_products_for_model(model_number: str, brand: Optional[str] = None, limit: int = 200) -> List[Dict[str, Any]]:
    print("INSIDE PRODUCTS_FOR_MODEL")
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            if brand:
                cur.execute("""
                    SELECT p.ps_num, p.name, p.manufacturer, p.appliance
                    FROM product_model_compat pmc
                    JOIN models m ON m.id = pmc.model_id
                    JOIN products p ON p.ps_num = pmc.ps_num
                    WHERE m.model_number ILIKE %s AND m.brand ILIKE %s
                    ORDER BY p.ps_num
                    LIMIT %s
                """, (model_number, brand, limit))
            else:
                cur.execute("""
                    SELECT p.ps_num, p.name, p.manufacturer, p.appliance
                    FROM product_model_compat pmc
                    JOIN models m ON m.id = pmc.model_id
                    JOIN products p ON p.ps_num = pmc.ps_num
                    WHERE m.model_number ILIKE %s
                    ORDER BY p.ps_num
                    LIMIT %s
                """, (model_number, limit))
            return _fetchall(cur)
    finally:
        put_conn(conn)

def check_compat(ps_num: str, model_number: str, brand: Optional[str] = None) -> Tuple[bool, Optional[int]]:
    """
    Returns (is_compatible, model_id_if_found).
    We first find the model row, then check existence in product_model_compat.
    """
    print("INSIDE CHECK_COMPAT")
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            if brand:
                cur.execute("""
                    SELECT id FROM models
                    WHERE model_number ILIKE %s AND brand ILIKE %s
                    LIMIT 1
                """, (model_number, brand))
            else:
                cur.execute("""
                    SELECT id FROM models
                    WHERE model_number ILIKE %s
                    ORDER BY brand NULLS LAST
                    LIMIT 1
                """, (model_number,))
            r = cur.fetchone()
            if not r:
                return (False, None)
            model_id = r[0]

            cur.execute("""
                SELECT 1 FROM product_model_compat
                WHERE ps_num = %s AND model_id = %s
                LIMIT 1
            """, (ps_num, model_id))
            r2 = cur.fetchone()
            return ((r2 is not None), model_id)
    finally:
        put_conn(conn)
