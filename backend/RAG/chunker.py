
import json, re
from pathlib import Path
from tqdm import tqdm
import tiktoken
from typing import Optional

# Tokenizer
enc = tiktoken.get_encoding("cl100k_base")
MAX_TOKENS = 800
OVERLAP = 100

# -------- helpers --------
def slug(s: str) -> str:
    s = (s or "").strip()
    s = re.sub(r"\s+", "-", s)
    s = re.sub(r"[^a-zA-Z0-9_\-]+", "", s)
    return s or "na"

def chunk_text(text, max_tokens=MAX_TOKENS, overlap=OVERLAP):
    toks = enc.encode(re.sub(r"[ \t]+\n", "\n", (text or "").strip()))
    step = max_tokens - overlap
    chunks = []
    for i in range(0, len(toks), step):
        part = enc.decode(toks[i:i+max_tokens]).strip()
        if part:
            chunks.append(part)
    return chunks

def _sanitize_meta(d: dict, default_appliance: Optional[str] = "Unknown") -> dict:
    """
    Keep only Pinecone-supported types: str, bool, int, float, list[str].
    Drop None and complex types. Optionally default appliance.
    """
    out = {}
    for k, v in (d or {}).items():
        if k == "text":
            continue
        if v is None:
            continue
        if isinstance(v, (str, bool, int, float)):
            out[k] = v
        elif isinstance(v, list):
            sv = [str(x) for x in v if isinstance(x, str)]
            if sv:
                out[k] = sv
        # ignore dicts/objects
    # make appliance safe
    if "appliance" in d and "appliance" not in out:
        if default_appliance is not None:
            out["appliance"] = default_appliance
        # else: omit it entirely
    return out

# -------- repairs --------
def process_repairs(path: str, out_path: str):
    with open(out_path, "w", encoding="utf-8") as out, open(path, "r", encoding="utf-8") as f:
        for line in tqdm(f, desc="repairs"):
            rec = json.loads(line)
            text = " ".join(str(rec.get(k, "")) for k in ["description","text","cause","solution","steps"])
            if not text.strip():
                continue

            app = rec.get("appliance")
            sym = rec.get("symptom")
            base_id = f"repair-{slug(app)}-{slug(sym)}"

            for i, chunk in enumerate(chunk_text(text)):
                raw = {
                    "id": f"{base_id}-{i}",
                    "source": "repairs",
                    "appliance": app,
                    "brand": rec.get("brand"),
                    "symptom": sym,
                    "url": rec.get("url"),
                    "title": rec.get("title") or sym,
                    "text": chunk,
                }
                meta = _sanitize_meta(raw)
                # add back text after sanitizing
                meta["text"] = chunk
                out.write(json.dumps(meta, ensure_ascii=False) + "\n")

# -------- articles --------
def process_articles(path: str, out_path: str):
    def join_sections(sections):
        parts = []
        for sec in sections or []:
            h = sec.get("heading")
            t = sec.get("text")
            if h: parts.append(str(h))
            if t: parts.append(str(t))
        return "\n\n".join(parts).strip()

    with open(out_path, "a", encoding="utf-8") as out, open(path, "r", encoding="utf-8") as f:
        for line in tqdm(f, desc="articles"):
            rec = json.loads(line)
            title = rec.get("title") or ""
            body  = join_sections(rec.get("sections"))
            full_text = f"{title}\n\n{body}".strip()
            if not full_text:
                continue

            base_id = f"article-{slug((rec.get('url') or 'unknown').split('/')[-1])}"

            for i, chunk in enumerate(chunk_text(full_text)):
                raw = {
                    "id": f"{base_id}-{i}",
                    "source": "articles",
                    "appliance": rec.get("appliance"),
                    "brand": rec.get("brand"),
                    "url": rec.get("url"),
                    "video_urls": rec.get("video_urls") or [],   # list[str] OK
                    "title": title,
                    "text": chunk,
                }
                meta = _sanitize_meta(raw)
                meta["text"] = chunk
                out.write(json.dumps(meta, ensure_ascii=False) + "\n")

# -------- products --------
def synthesize_product_facts(rec: dict) -> str:
    """
    Build a compact, retrieval-friendly 'fact sheet' for a product.
    Keep it under ~200-250 words so embeddings stay small & cheap.
    """
    name = rec.get("name") or ""
    ps = rec.get("partselect_number") or rec.get("ps_num") or ""
    mpn = rec.get("manufacturer_part_number") or rec.get("mpn") or ""
    manufacturer = rec.get("manufacturer") or ""
    manuf_for = rec.get("manufactured_for") or ""
    desc = rec.get("description") or ""
    inst_cx = rec.get("installation_complexity") or ""
    inst_time = rec.get("installation_time") or ""
    symptoms = rec.get("symptoms") or []
    model_xref = rec.get("model_cross_reference") or []

    brands = sorted({(m.get("brand") or "").strip() for m in model_xref if m.get("brand")})
    model_count = len(model_xref)

    lines = []
    if name: lines.append(name)
    if manufacturer or mpn:
        lines.append(f"Manufacturer: {manufacturer} | MPN: {mpn}".strip())
    if ps:
        lines.append(f"PartSelect #: {ps}")
    if manuf_for:
        lines.append(f"Manufactured for: {manuf_for}")
    if inst_cx or inst_time:
        lines.append(f"Install: {inst_cx} | {inst_time}".strip())
    if symptoms:
        lines.append("Common symptoms: " + ", ".join(symptoms[:8]))
    if desc:
        lines.append("What it is / does: " + re.sub(r"\s+", " ", desc).strip())
    if model_count:
        lines.append(f"Compatible models: ~{model_count} (brands: {', '.join(brands[:8])})")
    return "\n".join([s for s in lines if s])

def process_products(in_jsonl: str, out_jsonl: str):
    """
    Create small 'fact sheet' chunks for products so they become retrievable.
    The authoritative product truth still lives in RDS.
    """
    out_path = Path(out_jsonl)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(in_jsonl, "r", encoding="utf-8") as fin, open(out_jsonl, "a", encoding="utf-8") as out:
        for line in tqdm(fin, desc="products→chunks"):
            rec = json.loads(line)
            facts = synthesize_product_facts(rec)
            if not facts.strip():
                continue
            model_xref = rec.get("model_cross_reference") or []
            brand_set = sorted({(m.get("brand") or "").strip() for m in model_xref if m.get("brand")})

            ps = rec.get("partselect_number") or rec.get("ps_num") or slug(rec.get("name") or "")
            base_id = f"product-{slug(ps)}"

            raw = {
                "id": f"{base_id}-0",
                "source": "products",
                "appliance": rec.get("appliance"),
                "ps_num": ps,
                "mpn": rec.get("manufacturer_part_number") or rec.get("mpn"),
                "manufacturer": rec.get("manufacturer"),
                "product_url": rec.get("product_url"),
                "main_image": rec.get("main_image"),
                "brand_set": brand_set,                  # list[str] OK
                "model_count": len(model_xref),
                "has_video": bool(rec.get("video_url")),
                "title": rec.get("name") or "",
                "text": facts,
            }
            meta = _sanitize_meta(raw)
            meta["text"] = facts
            out.write(json.dumps(meta, ensure_ascii=False) + "\n")

# -------- main --------
def main():
    process_repairs("./data/repair_data/repairs.jsonl", "./RAG/chunks/chunks.jsonl")
    process_articles("./data/blog_data/filtered_articles.jsonl", "./RAG/chunks/chunks.jsonl")
    process_products("./data/parts1/enriched/product_details_with_main_image.jsonl",
                     "./RAG/chunks/chunks.jsonl")
    print("Chunking complete → ./RAG/chunks/chunks.jsonl")

if __name__ == "__main__":
    main()
