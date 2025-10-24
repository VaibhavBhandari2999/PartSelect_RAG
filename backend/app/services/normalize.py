# services/normalize.py
import re
from typing import Optional, List, Set, Dict

PS_RE = re.compile(r"(?i)\bps[-\s]?(\d{5,})\b")
MPN_RE = re.compile(r"\b(?!PS[-\s]?\d{5,})[A-Z0-9][A-Z0-9\-]{2,19}\b", re.IGNORECASE)

FIELD_KEYWORDS = {
    "price": {"price", "cost"},
    "availability": {"availability", "stock", "in stock", "out of stock"},
    "description": {"description"},
    "installation_complexity": {"install complexity", "complexity", "difficulty", "very easy", "easy", "hard"},
    "installation_time": {"install time", "installation time", "time to install", "15-30", "30-60"},
    "rating_value": {"rating", "stars", "average rating"},
    "rating_count": {"reviews", "review count"},
    "main_image": {"image", "images", "photo", "picture"},
    "video_url": {"video", "install video", "part video"},
    "product_url": {"link", "product page", "open", "where to buy"},
    "manufacturer": {"manufacturer", "oem"},
    "manufactured_for": {"manufactured for", "compatible brand for"},
    "appliance": {"appliance"},
}

MEDIA_HINTS = {"image", "images", "photo", "picture", "video", "install video", "media"}

SORT_HINTS = {
    "price": {"cheapest", "expensive", "price", "cost", "low to high", "high to low"},
    "rating": {"top-rated", "highest rated", "rating", "best"},
}

def normalize_ps(raw: str) -> str:
    raw = raw.strip().upper().replace(" ", "").replace("-", "")
    if raw.startswith("PS"):
        return f"PS{raw[2:]}"
    return raw

def detect_ps_nums(text: str) -> List[str]:
    ps = []
    for m in PS_RE.finditer(text):
        ps.append(normalize_ps("PS" + m.group(1)))
    seen: Set[str] = set()
    out: List[str] = []
    for p in ps:
        if p not in seen:
            out.append(p)
            seen.add(p)
    return out

def detect_mpn(text: str) -> Optional[str]:
    cands = []
    for m in MPN_RE.finditer(text):
        token = m.group(0).upper()
        if not token.startswith("PS"):
            cands.append(token)
    return cands[0] if cands else None

def detect_fields(text: str) -> List[str]:
    t = text.lower()
    found = set()
    for field, keys in FIELD_KEYWORDS.items():
        if any(k in t for k in keys):
            found.add(field)
    return list(found)

def detect_media_type(text: str) -> str:
    t = text.lower()
    has_img = any(k in t for k in {"image", "images", "photo", "picture"})
    has_vid = any(k in t for k in {"video", "install video"})
    if has_img and has_vid:
        return "both"
    if has_vid:
        return "video"
    if has_img:
        return "image"
    return "both" if any(k in t for k in MEDIA_HINTS) else "both"

def detect_filters(text: str) -> Dict:
    t = text.lower()
    filters: Dict = {}
    price_m = re.search(r"(?:under|<=|<|\$)\s*\$?\s*(\d{1,4}(?:\.\d{1,2})?)", t)
    if price_m:
        try:
            filters["max_price"] = float(price_m.group(1))
        except ValueError:
            pass
    if any(k in t for k in SORT_HINTS["price"]):
        filters["sort_by"] = "price"
    elif any(k in t for k in SORT_HINTS["rating"]):
        filters["sort_by"] = "rating"
    return filters

def extract_keywords(text: str, ps_nums: List[str], mpn: Optional[str]) -> str:
    t = text
    for ps in ps_nums:
        t = re.sub(re.escape(ps), " ", t, flags=re.IGNORECASE)
    if mpn:
        t = re.sub(re.escape(mpn), " ", t, flags=re.IGNORECASE)
    t = re.sub(r"\s+", " ", t).strip()
    return t
