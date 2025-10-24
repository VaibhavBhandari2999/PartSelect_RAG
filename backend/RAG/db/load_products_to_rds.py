import os, sys, json, re
from pathlib import Path
from collections import defaultdict
from dotenv import load_dotenv
from tqdm import tqdm

from sqlalchemy import create_engine, text
from psycopg2.extras import execute_values

# ---------- config ----------
load_dotenv()
DB_URL = os.environ.get("DATABASE_URL")
if not DB_URL:
    print("DATABASE_URL not set"); sys.exit(1)

INPUT = "data/parts1/enriched/product_details_with_main_image.jsonl"
SCHEMA_FILE = "./RAG/db/schema.sql"

engine = create_engine(DB_URL, pool_pre_ping=True)

# ---------- utils ----------
def run_schema(engine):
    with engine.begin() as conn, open(SCHEMA_FILE, "r", encoding="utf-8") as f:
        sql = f.read()
        for stmt in [s.strip() for s in sql.split(";") if s.strip()]:
            conn.execute(text(stmt))
    print("Schema ensured.")

def load_jsonl(path):
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)

def detect_code_type(c: str) -> str:
    if c.upper().startswith("PS"):
        return "PS"
    elif re.match(r"^[A-Z]{1,3}\d{4,}$", c):
        return "MPN"
    return "OTHER"

# ---------- phase 1: parse + stage in memory ----------
def stage_data(path):
    products = []                # rows for products
    models_set = {}              # key: (brand, model_number) -> description (first seen)
    symptoms_set = set()         # tuples of (name, appliance)
    compat_edges = []            # (ps_num, brand, model_number)
    symptom_edges = []           # (ps_num, name, appliance)
    replaces_rows = []           # (ps_num, code, typ)

    for rec in tqdm(load_jsonl(path), desc="Parse JSONL"):
        ps = rec.get("partselect_number") or rec.get("ps_num")
        if not ps:
            continue

        # ------- products row -------
        products.append((
            ps,
            rec.get("manufacturer_part_number") or rec.get("mp_num") or rec.get("mpn"),
            rec.get("name"),
            rec.get("manufacturer"),
            rec.get("manufactured_for"),
            rec.get("price"),
            rec.get("availability"),
            rec.get("description"),
            rec.get("installation_complexity"),
            rec.get("installation_time"),
            rec.get("main_image"),
            rec.get("video_url"),
            rec.get("rating_value"),
            rec.get("rating_count"),
            rec.get("appliance"),
            rec.get("product_url"),
        ))

        # ------- models + compat -------
        for m in (rec.get("model_cross_reference") or []):
            brand = (m.get("brand") or "").strip()
            model = (m.get("model_number") or "").strip()
            if not brand or not model:
                continue
            if (brand, model) not in models_set:
                models_set[(brand, model)] = m.get("description")
            compat_edges.append((ps, brand, model))

        # ------- symptoms + edges -------
        for s in (rec.get("symptoms") or []):
            name = (s or "").strip()
            if not name:
                continue
            app = (rec.get("appliance") or "").strip() or None
            symptoms_set.add((name, app))
            symptom_edges.append((ps, name, app))

        # ------- replaces -------
        for raw in (rec.get("replaces") or []):
            code = str(raw or "").strip()
            if not code:
                continue
            replaces_rows.append((ps, code, detect_code_type(code)))

    return products, models_set, symptoms_set, compat_edges, symptom_edges, replaces_rows

# ---------- phase 2: bulk load ----------
def bulk_insert_products(conn, rows, batch=5000):
    # columns order must match tuple above
    sql = """
        INSERT INTO products
        (ps_num, mp_num, name, manufacturer, manufactured_for,
         price, availability, description, installation_complexity,
         installation_time, main_image, video_url, rating_value,
         rating_count, appliance, product_url)
        VALUES %s
        ON CONFLICT (ps_num) DO UPDATE SET
          mp_num=excluded.mp_num,
          name=excluded.name,
          manufacturer=excluded.manufacturer,
          manufactured_for=excluded.manufactured_for,
          price=excluded.price,
          availability=excluded.availability,
          description=excluded.description,
          installation_complexity=excluded.installation_complexity,
          installation_time=excluded.installation_time,
          main_image=excluded.main_image,
          video_url=excluded.video_url,
          rating_value=excluded.rating_value,
          rating_count=excluded.rating_count,
          appliance=excluded.appliance,
          product_url=excluded.product_url
    """
    cur = conn.connection.cursor()
    for i in range(0, len(rows), batch):
        execute_values(cur, sql, rows[i:i+batch])
    cur.close()

def bulk_upsert_models(conn, models_map, batch=5000):
    # models_map: {(brand, model): description}
    rows = [(b, m, models_map[(b, m)]) for (b, m) in models_map.keys()]
    sql = """
        INSERT INTO models (brand, model_number, description)
        VALUES %s
        ON CONFLICT (brand, model_number)
        DO UPDATE SET description = COALESCE(models.description, excluded.description)
    """
    cur = conn.connection.cursor()
    for i in range(0, len(rows), batch):
        execute_values(cur, sql, rows[i:i+batch])
    cur.close()

def fetch_model_ids(conn):
    # Pull entire models table once; build (brand, model) -> id
    res = conn.execute(text("SELECT id, brand, model_number FROM models"))
    return {(r[1], r[2]): r[0] for r in res.fetchall()}

def bulk_insert_compat(conn, edges, model_id_map, batch=10000):
    # edges: (ps, brand, model)
    to_ins = []
    for ps, b, m in edges:
        mid = model_id_map.get((b, m))
        if mid:
            to_ins.append((ps, mid))
    if not to_ins: return
    sql = """
        INSERT INTO product_model_compat (ps_num, model_id)
        VALUES %s
        ON CONFLICT DO NOTHING
    """
    cur = conn.connection.cursor()
    for i in range(0, len(to_ins), batch):
        execute_values(cur, sql, to_ins[i:i+batch])
    cur.close()

def bulk_upsert_symptoms(conn, symptoms_set, batch=5000):
    # symptoms_set: {(name, appliance)}
    rows = [(n, a) for (n, a) in symptoms_set]
    sql = """
        INSERT INTO symptoms (name, appliance)
        VALUES %s
        ON CONFLICT (name, appliance) DO NOTHING
    """
    cur = conn.connection.cursor()
    for i in range(0, len(rows), batch):
        execute_values(cur, sql, rows[i:i+batch])
    cur.close()

def fetch_symptom_ids(conn):
    res = conn.execute(text("SELECT id, name, appliance FROM symptoms"))
    return {(r[1], r[2]): r[0] for r in res.fetchall()}

def bulk_insert_product_symptom(conn, edges, sym_id_map, batch=10000):
    # edges: (ps, name, appliance)
    to_ins = []
    for ps, n, a in edges:
        sid = sym_id_map.get((n, a))
        if sid:
            to_ins.append((ps, sid))
    if not to_ins: return
    sql = """
        INSERT INTO product_symptom (ps_num, symptom_id)
        VALUES %s
        ON CONFLICT DO NOTHING
    """
    cur = conn.connection.cursor()
    for i in range(0, len(to_ins), batch):
        execute_values(cur, sql, to_ins[i:i+batch])
    cur.close()

def bulk_insert_replaces(conn, rows, batch=10000):
    # rows: (ps_num, code, type)
    if not rows: return
    sql = """
        INSERT INTO product_replaces (ps_num, replaced_code, code_type)
        VALUES %s
        ON CONFLICT DO NOTHING
    """
    cur = conn.connection.cursor()
    for i in range(0, len(rows), batch):
        execute_values(cur, sql, rows[i:i+batch])
    cur.close()

# ---------- main ----------
def main():
    run_schema(engine)

    print("Staging data in memory…")
    products, models_map, symptoms_set, compat_edges, symptom_edges, replaces_rows = stage_data(INPUT)

    with engine.begin() as conn:
        print(f"Bulk upsert products ({len(products)})…")
        bulk_insert_products(conn, products)

        print(f"Bulk upsert models ({len(models_map)})…")
        bulk_upsert_models(conn, models_map)

        print("Map model ids…")
        model_id_map = fetch_model_ids(conn)

        print(f"Bulk insert compat edges ({len(compat_edges)})…")
        bulk_insert_compat(conn, compat_edges, model_id_map)

        print(f"Bulk upsert symptoms ({len(symptoms_set)})…")
        bulk_upsert_symptoms(conn, symptoms_set)

        print("Map symptom ids…")
        symptom_id_map = fetch_symptom_ids(conn)

        print(f"Bulk insert product_symptom edges ({len(symptom_edges)})…")
        bulk_insert_product_symptom(conn, symptom_edges, symptom_id_map)

        print(f"Bulk insert product_replaces ({len(replaces_rows)})…")
        bulk_insert_replaces(conn, replaces_rows)

    print("Done.")

if __name__ == "__main__":
    main()
