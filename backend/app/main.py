import os, uuid
from typing import Optional, List, Dict, Callable
from fastapi import FastAPI, Response, Cookie, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv
from decimal import Decimal
from app.schemas import Intent
from app.schemas import ChatRequest, ChatResponse
from app.llm.organizer import classify_intent_with_context, OrganizerResult
from app.services.compat_service import compatibility_lookup, format_compat_response_as_string
from app.search.pinecone_search import pinecone_retrieve
from app.llm.controller_product_info import handle_product_info_sync
from app.orchestrator import (
    product_info_generic as llm_product_info_generic,
    product_info_attribute as llm_product_info_attribute,
    compatibility as llm_compatibility,
    troubleshooting as llm_troubleshooting,
    install as llm_install,
)
import logging, traceback
from fastapi import Request
from fastapi.responses import JSONResponse

import json


# import organizer

load_dotenv()
# client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
client = OpenAI(api_key=os.getenv("DEEPSEEK_R1_KEY"),base_url="https://openrouter.ai/api/v1")

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("instalily")

app = FastAPI(title="PartSelect Chat API", debug=True)


#in memory for now, can be replaced with db later
SESSIONS: dict[str, List[dict]] = {}

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Session-Id"],
)

class ChatIn(BaseModel):
    message: str
    intent: Optional[str] = None                # "product_info" | "compatibility" | "troubleshooting" | "install"
    sub_intent: Optional[str] = None            # "generic" | "attribute"  (only for product_info)
    requested_attribute: Optional[str] = None   # e.g., "price"
    ps_num: Optional[str] = None
    model_number: Optional[str] = None
    brand: Optional[str] = None
    appliance: Optional[str] = None
    symptom: Optional[str] = None

class ChatOut(BaseModel):
    role: str = "assistant"
    content: Optional[str] = None
    html: Optional[str] = None


def keep_last(history: List[dict], n: int = 12) -> List[dict]:
    return history[-n:]

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    tb = traceback.format_exc()
    logger.exception("Unhandled exception on %s %s: %s\n%s",
                     request.method, request.url.path, exc, tb)
    # Return full trace in DEV; in prod, remove "traceback"
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc), "traceback": tb},
    )

def get_or_create_session_id(
    response: Response,
    sid_cookie: Optional[str],
    sid_header: Optional[str],
) -> str:
    """
    Prefer X-Session-Id header; fall back to cookie; create if absent.
    Also reflects the SID back via response headers and a best-effort cookie.
    """
    sid = sid_header or sid_cookie
    new_session = False
    if not sid:
        sid = str(uuid.uuid4())
        new_session = True

    # return SID in a readable header for the browser
    response.headers["X-Session-Id"] = sid
    response.headers["Access-Control-Expose-Headers"] = "X-Session-Id"

    # best-effort cookie (useful when same-origin)
    if new_session:
        response.set_cookie(
            "sid",
            sid,
            httponly=True,
            samesite="lax",
            secure=False,          # set True under HTTPS
            max_age=60 * 60 * 24 * 7,
        )
    return sid

def get_history(sid: str) -> List[dict]:
    return SESSIONS.get(sid, [])

def save_history(sid: str, history: List[dict]) -> None:
    SESSIONS[sid] = keep_last(history)

def append_exchange(history: List[dict], user_text: str, assistant_text: str) -> List[dict]:
    history.append({"role": "user", "content": user_text})
    history.append({"role": "assistant", "content": assistant_text})
    return keep_last(history)


#--------helpers-------
def _symptom_hint_from_org_or_text(org, user_text: str) -> Optional[str]:
    s = (getattr(org, "entities", None) and getattr(org.entities, "symptom", None)) or ""
    s = (s or "").strip()
    if s:
        return s
    low = user_text.lower()
    for cand in (
        "leaking", "noisy", "not draining", "won't start", "wont start",
        "not cleaning", "running too long", "ice maker", "freezer too warm",
        "door latch", "won’t start"
    ):
        if cand in low:
            return cand
    return None

def run_intent_step(user_text: str, history: List[dict]) -> OrganizerResult:
    """
    Calls your context-aware organizer and returns OrganizerResult.
    """
    return classify_intent_with_context(user_text, history)

def handle_product_info(user_text: str, org: OrganizerResult) -> str:
    """
    Placeholder: later call your SQL/runSQL pipeline.
    For now, a simple echo card.
    """
    result = handle_product_info_sync(user_text, client, llm_model="gpt-4o-mini")
    sanitized = _de_decimalize(result)
    return sanitized
    # return json.dumps(result, ensure_ascii=False)

def handle_install(user_text: str, org) -> str:
    """
    Pinecone retrieval for install. Returns raw retrieval JSON (no LLM composition yet).
    Filters map to your chunks metadata: source='articles'.
    """
    symptom_hint = _symptom_hint_from_org_or_text(org, user_text)
    retrieval = pinecone_retrieve(
        query_text=user_text,
        intent="install",
        top_k=8,
        symptom=symptom_hint,
        return_vectors=False,
        return_query_vector=False,
    )
    return json.dumps({"retrieval": retrieval}, ensure_ascii=False)


def handle_troubleshoot(user_text: str, org) -> str:
    """
    Pinecone retrieval for troubleshoot. Returns raw retrieval JSON (no LLM composition yet).
    Filters map to your chunks metadata: source='repairs' (+ exact symptom match when available).
    """
    symptom_hint = _symptom_hint_from_org_or_text(org, user_text)
    retrieval = pinecone_retrieve(
        query_text=user_text,
        intent="troubleshoot",
        top_k=8,
        symptom=symptom_hint,
        return_vectors=False,
        return_query_vector=False,
    )
    print("--------------",retrieval)
    return json.dumps({"retrieval": retrieval}, ensure_ascii=False)

def handle_compatibility(user_text: str, org) -> str:
    """
    Uses RDS to check/view compatibility.
    Accepts PS number or MPN (we resolve to PS) and model number (with optional brand).
    """
    ents = org.entities
    ps_num = getattr(ents, "ps_num", None)
    model_number = getattr(ents, "model_number", None)
    brand = getattr(ents, "brand", None)

    payload = compatibility_lookup(ps_num, model_number, brand)
    return format_compat_response_as_string(payload)

def _de_decimalize(obj):
    if isinstance(obj, Decimal):
        try:
            return float(obj)
        except Exception:
            return str(obj)
    if isinstance(obj, dict):
        return {k: _de_decimalize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_de_decimalize(v) for v in obj]
    return obj


def handle_other(user_text: str, org: OrganizerResult) -> str:
    ent = org.entities.model_dump()
    return f"Got it! Intent is '{org.intent.value}'.\nEntities: {ent}"


INTENT_ROUTER: Dict[str, Callable[[str, OrganizerResult], str]] = {
    Intent.product_info.value: handle_product_info,
    Intent.install.value: handle_install,
    Intent.troubleshoot.value: handle_troubleshoot,
    Intent.compatibility.value: handle_compatibility,
    Intent.other.value: handle_other,
}

def route_intent(user_text: str, org: OrganizerResult) -> str:
    """
    Dispatch to a handler based on intent.
    """
    handler = INTENT_ROUTER.get(org.intent.value, handle_other)
    return handler(user_text, org)


# ========= FASTAPI ENDPOINTS =========

@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.post("/api/reset")
def reset(sid: Optional[str] = Cookie(None)):
    if sid and sid in SESSIONS:
        SESSIONS.pop(sid)
    return {"status": "cleared"}

# @app.post("/api/chat", response_model=ChatResponse)
# def chat_endpoint(
#     req: ChatRequest,
#     response: Response,
#     sid_cookie: Optional[str] = Cookie(None),
#     sid_header: Optional[str] = Header(None, alias="X-Session-Id"),
# ):
#     """
#     1) Session: issue/read SID, load history
#     2) Intent: classify with context; if needs clarification, reply immediately
#     3) Routing: call handler based on intent; store history
#     """
#     try:
#         # ---- (1) session management
#         sid = get_or_create_session_id(response, sid_cookie, sid_header)
#         history = get_history(sid)

#         # ---- (2) intent step
#         org: OrganizerResult = run_intent_step(req.user_message, history)

#         if org.needs_clarification:
#             # store Q&A turn and return early
#             assistant_text = org.clarification_question or "Can you clarify?"
#             history = append_exchange(history, req.user_message, assistant_text)
#             save_history(sid, history)
#             return ChatResponse(
#                 reply=assistant_text,
#                 intent=org.intent.value,
#                 entities=org.entities.model_dump(),
#                 needs_clarification=True
#             )

#         # ---- (3) routing
#         assistant_text = route_intent(req.user_message, org)

#         # persist history
#         history = append_exchange(history, req.user_message, assistant_text)
#         save_history(sid, history)

#         return ChatResponse(
#             reply=assistant_text,
#             intent=org.intent.value,
#             entities=org.entities.model_dump(),
#             needs_clarification=False
#         )

#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

UNSUPPORTED_APPLIANCES = [
    "dryer", "microwave", "range", "oven",
    "stove", "cooktop", "air conditioner", "ac", "heater"
]

# @app.post("/api/chat", response_model=ChatResponse)
# def chat_endpoint(
#     req: ChatRequest,
#     response: Response,
#     sid_cookie: Optional[str] = Cookie(None),
#     sid_header: Optional[str] = Header(None, alias="X-Session-Id"),
# ):
#     """
#     1) Session: issue/read SID, load history
#     2) Intent: classify with context; if needs clarification, reply immediately
#     3) Routing: call handler based on intent; store history
#     """
#     try:
#         # ---- (1) session management
#         sid = get_or_create_session_id(response, sid_cookie, sid_header)
#         history = get_history(sid)

#         text_lower = req.user_message.lower()
#         if any(word in text_lower for word in UNSUPPORTED_APPLIANCES):
#             msg = (
#                 "I can currently help only with **Dishwasher** and **Refrigerator** parts, "
#                 "installation, and troubleshooting. "
#                 "Please ask about those appliances!"
#             )
#             # Optionally record this in history
#             sid = get_or_create_session_id(response, sid_cookie, sid_header)
#             history = get_history(sid)
#             history = append_exchange(history, req.user_message, msg)
#             save_history(sid, history)

#             return ChatResponse(
#                 reply=msg,
#                 intent="unsupported",
#                 entities={},
#                 needs_clarification=False,
#             )

#         # ---- (2) intent step
#         org: OrganizerResult = run_intent_step(req.user_message, history)

#         if org.needs_clarification:
#             assistant_text = org.clarification_question or "Can you clarify?"
#             history = append_exchange(history, req.user_message, assistant_text)
#             save_history(sid, history)
#             return ChatResponse(
#                 reply=assistant_text,
#                 intent=org.intent.value if hasattr(org.intent, "value") else str(org.intent),
#                 entities=org.entities.model_dump(),
#                 needs_clarification=True,
#             )

#         # ---- (3) routing: choose handler based on intent
#         intent_val = org.intent.value if hasattr(org.intent, "value") else str(org.intent)
#         intent_val = intent_val.lower().strip()

#         if intent_val == "product_info":
#             assistant_text = handle_product_info(req.user_message, org)

#         elif intent_val in ("install", "installation"):
#             # calls your Pinecone-backed install handler (returns raw retrieval JSON for now)
#             assistant_text = handle_install(req.user_message, org)

#         elif intent_val in ("troubleshoot", "troubleshooting"):
#             # calls your Pinecone-backed troubleshoot handler (returns raw retrieval JSON for now)
#             assistant_text = handle_troubleshoot(req.user_message, org)

#         elif intent_val == "compatibility":
#             assistant_text = handle_compatibility(req.user_message, org)

#         else:
#             assistant_text = handle_other(req.user_message, org)

#         # ---- (4) persist history
#         history = append_exchange(history, req.user_message, assistant_text)
#         save_history(sid, history)

#         # ---- (5) return
#         return ChatResponse(
#             reply=assistant_text,
#             intent=intent_val,
#             entities=org.entities.model_dump(),
#             needs_clarification=False,
#         )

#     except Exception as e:
#         # You can log e here if you have a logger
#         raise HTTPException(status_code=500, detail=str(e))

import re
from decimal import Decimal

def _to_float(val):
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, Decimal):
        return float(val)
    s = str(val).strip().replace(",", "")
    try:
        return float(s)
    except Exception:
        return None

_time_re = re.compile(r"(?P<min>\d+)\s*[-–]\s*(?P<max>\d+)")

def _parse_time_range(s):
    if not s:
        return None, None
    m = _time_re.search(str(s))
    if not m:
        return None, None
    return int(m.group("min")), int(m.group("max"))

def _availability_norm(s):
    if not s:
        return "unknown", "Check availability"
    sl = str(s).strip().lower()
    if sl in ("in stock", "instock", "available"):
        return "in_stock", "In Stock"
    if "limited" in sl:
        return "limited", "Limited Stock"
    if sl in ("out of stock", "oos", "unavailable"):
        return "out_of_stock", "Out of Stock"
    return "unknown", "Call to check availability"

def _map_troubleshoot_for_llm(result_dict, org=None):
    """
    Accepts your Pinecone result (like the one you printed). Builds a TroubleshootingPayload context:
      - symptom (from organizer if available)
      - steps[] (1–3 concise steps)
      - related_parts[] from the top hits (ps_num + product_url + short reason)
      - optional video_urls[]
    """
    src = result_dict or {}
    hits = []
    # Your printout had shape: {"hits":[{"metadata": {...}, "text": "..."} , ...]}
    if isinstance(src.get("hits"), list):
        hits = src["hits"]

    # Symptom: prefer organizer, fall back to debug.symptom_input or generic
    symptom = None
    if org and getattr(org, "entities", None):
        symptom = org.entities.model_dump().get("symptom")
    if not symptom:
        symptom = (src.get("debug") or {}).get("symptom_input") or "Ice maker not working"

    # Build steps (concise, friendly). Use generic diagnostic flow for ice makers.
    steps = [
        {
            "title": "Check water supply",
            "detail": "Ensure the fridge water line is on and not kinked. Replace the water filter if it's over 6 months old."
        },
        {
            "title": "Inspect the ice maker",
            "detail": "Confirm the ice maker is switched ON, the bail arm is down, and the mold isn't jammed with ice."
        },
        {
            "title": "Test fill & valve",
            "detail": "Run a test cycle if available. If no fill, the inlet valve or lines may be blocked or faulty."
        }
    ]

    # Related parts from top hits (limit 3–4)
    related_parts = []
    video_urls = []
    for h in hits[:4]:
        md = h.get("metadata") or {}
        ps = md.get("ps_num")
        url = md.get("product_url") or (f"https://www.partselect.com/{ps}.htm" if ps else None)
        name = h.get("text", "").split("\n", 1)[0] or md.get("title")
        reason = "Common fix for ice maker not working"
        related_parts.append({
            "ps_num": ps,
            "name": name,
            "product_url": url,
            "reason": reason
        })
        # If your index carries video flags/links, collect them
        if md.get("has_video") and md.get("video_url"):
            video_urls.append(md.get("video_url"))

    # De-dupe empty entries
    related_parts = [p for p in related_parts if p.get("ps_num")]

    ctx = {
        "symptom": symptom,
        "summary": "Start with water supply and filter, then check the ice maker switch/arm and run a test fill.",
        "steps": steps,
        "tools": ["Towel", "Multimeter (optional)"],
        "severity": "medium",
        "time_minutes_estimate": 20,
        "related_parts": related_parts or None,
        "video_urls": video_urls or None,
        "followups": ["Want install steps for one of these parts?"],
        "citations": None,
    }
    return ctx


def _map_product_for_llm(result_dict):
    """
    Accepts your handler output (which might be {"type":"single","data":{...}}).
    Returns a dict shaped for ProductInfoGeneric -> {"product": {...}}.
    """
    src = result_dict.get("product") or result_dict.get("data") or result_dict
    ps_num = src.get("ps_num") or src.get("partselect_number") or src.get("psNum")
    price_value = _to_float(src.get("price") or src.get("price_value"))

    avail_enum, avail_disp = _availability_norm(src.get("availability"))

    tmin, tmax = _parse_time_range(src.get("installation_time"))
    install = {
        "difficulty": src.get("installation_complexity"),
        "time_min": tmin,
        "time_max": tmax,
    }

    product = {
        "ps_num": ps_num,
        "name": src.get("name"),
        "brand": src.get("manufacturer"),
        "appliance": src.get("appliance"),
        "price": {"value": price_value, "display": (f"${price_value:,.2f}" if price_value is not None else None)},
        "availability": avail_enum,
        "availability_display": avail_disp,
        "manufacturer": src.get("manufacturer"),
        "manufactured_for": src.get("manufactured_for"),
        "description": src.get("description"),
        "install": install,
        "product_url": src.get("product_url") or (f"https://www.partselect.com/{ps_num}.htm" if ps_num else None),
        "image_url": src.get("main_image") or src.get("image_url"),
        "video_url": src.get("video_url"),
        "rating_value": _to_float(src.get("rating_value")),
        "rating_count": int(src.get("rating_count")) if src.get("rating_count") is not None else None,
        "replaces": src.get("replaces"),
        "cross_reference_models": src.get("model_cross_reference"),
    }
    # Remove None-only keys that might upset strict UIs (optional)
    return {"product": product}

import re

def _fallback_url(ps_num):
    return f"https://www.partselect.com/{ps_num}.htm" if ps_num else None

def _get_entity(org, key):
    try:
        if getattr(org, "entities", None):
            d = org.entities.model_dump()
            return d.get(key)
    except Exception:
        pass
    return None

def _pick(*vals):
    for v in vals:
        if v not in (None, "", [], {}):
            return v
    return None

def _map_compat_for_llm(result_dict, org=None):
    """
    Accepts your handler output (often {'input': {...}, 'retrieval': {...}, 'match_count': int, 'products': [...]})
    Returns orchestrator-ready context for CompatibilityPayload.
    """
    src = result_dict or {}
    src_input = src.get("input", {}) or {}
    ret = src.get("retrieval", {}) or {}

    # 1) Entities
    ps_from_org = _get_entity(org, "ps_num")
    mdl_from_org = _get_entity(org, "model_number")
    brand_from_org = _get_entity(org, "brand")

    subject_ps_num = _pick(ps_from_org, src.get("subject_ps_num"), src_input.get("ps_num"), src.get("ps_num"))
    model_number  = _pick(mdl_from_org, src_input.get("model_number"), ret.get("model_number"), src.get("model_number"))
    brand         = _pick(brand_from_org, src_input.get("brand"), ret.get("brand"), src.get("brand"))

    # 2) Alternatives (if any)
    alts_raw = src.get("alternatives") or src.get("products") or []
    alternatives = []
    for a in alts_raw if isinstance(alts_raw, list) else []:
        ps = _pick(a.get("ps_num"), a.get("partselect_number"), a.get("ps"), a.get("psNum"))
        nm = _pick(a.get("name"), a.get("title"), a.get("product_name"))
        why = _pick(a.get("why"), a.get("reason"), a.get("note"))
        alternatives.append({
            "ps_num": ps,
            "name": nm,
            "product_url": a.get("product_url") or _fallback_url(ps) if ps else None,
            "why": why
        })

    # 3) Verdict heuristic (use your own flags if present)
    verdict_src = _pick(src.get("verdict"), ret.get("verdict"))
    compatible_flag = _pick(src.get("compatible"), ret.get("compatible"))
    match_count = src.get("match_count")
    reason = _pick(src.get("reason"), ret.get("reason"))

    if not model_number:
        verdict = "unknown"
        reason = reason or "Model number not provided."
    elif verdict_src in ("compatible", "incompatible", "unknown"):
        verdict = verdict_src
    elif compatible_flag is True:
        verdict = "compatible"
        reason = reason or "Catalog lists this part as a fit for the specified model."
    elif compatible_flag is False:
        verdict = "incompatible"
        reason = reason or "Catalog indicates the part does not fit the specified model."
    elif isinstance(match_count, int) and match_count == 0:
        verdict = "unknown"
        reason = reason or "No fit data found for the specified model."
    else:
        verdict = "unknown"
        reason = reason or "Insufficient data to determine compatibility."

    models_considered = _pick(src.get("models_considered"), ret.get("models_considered")) or ([model_number] if model_number else [])

    ctx = {
        "subject_ps_num": subject_ps_num,
        "product_url": src.get("product_url") or _fallback_url(subject_ps_num),
        "model": {"number": model_number, "brand": brand},
        "verdict": verdict,
        "reason": reason,
        "models_considered": models_considered,
        "alternatives": alternatives,
        "followups": ["Need install steps for the selected part?"],
        "citations": src.get("citations") or ret.get("citations"),
    }

    # Minimal guarantees for schema
    if not ctx["subject_ps_num"]:
        # Try to scrape a PS code from raw text as last resort
        blob = json.dumps(src, ensure_ascii=False)
        m = re.search(r"\bPS\d+\b", blob.upper())
        if m:
            ctx["subject_ps_num"] = m.group(0)
            ctx["product_url"] = _fallback_url(ctx["subject_ps_num"])

    return ctx

def _extract_ps_num_from_any(obj):
    # Try multiple likely locations: organizer entities, top-level, nested retrieval payloads
    try:
        # 1) Common places
        for k in ("ps_num", "partselect_number", "psNum", "partselectNumber"):
            v = obj.get(k)
            if v:
                return str(v).strip().upper()
        # 2) Nested typical shapes you might have
        ret = obj.get("retrieval") or {}
        data = obj.get("data") or {}
        for cand in (ret, data):
            for k in ("ps_num", "partselect_number", "psNum", "partselectNumber"):
                v = (cand or {}).get(k)
                if v:
                    return str(v).strip().upper()
            # also try a nested 'best_match' or 'product' node
            bm = (cand or {}).get("best_match") or (cand or {}).get("product") or {}
            for k in ("ps_num", "partselect_number", "psNum", "partselectNumber"):
                v = (bm or {}).get(k)
                if v:
                    return str(v).strip().upper()
        return None
    except Exception:
        return None

def _text_to_steps(text: str):
    """
    Convert a blob of retrieved install text into [{order, text}, ...].
    Recognizes '1.' / '1)' / 'Step 1' / bullet lines; otherwise returns a single step.
    """
    if not text:
        return []
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    # group into steps on numbered prefixes
    step_chunks = []
    current = []
    for ln in lines:
        if re.match(r"^(step\s*\d+[\.:)]|[\d]+[\.:)]\s+)", ln, re.I):
            if current:
                step_chunks.append(" ".join(current))
                current = []
            # strip the numbering
            ln = re.sub(r"^(step\s*\d+[\.:)]|[\d]+[\.:)]\s+)", "", ln, flags=re.I).strip()
            current.append(ln)
        else:
            current.append(ln)
    if current:
        step_chunks.append(" ".join(current))
    if not step_chunks:
        step_chunks = ["Disconnect power and water supply. Follow the instructions to remove the old part and install the new one."]
    return [{"order": i + 1, "text": chunk} for i, chunk in enumerate(step_chunks)]

def _map_install_for_llm(result_dict, org=None):
    """
    Accepts your install handler output (often shaped like {'retrieval': {...}}).
    Builds the context expected by InstallPayload: { ps_num, product_url, steps[], ... }.
    """
    src = result_dict or {}
    # Try to get ps_num from organizer first
    ps_from_org = None
    if org and getattr(org, "entities", None):
        ps_from_org = getattr(org.entities, "ps_num", None) or org.entities.model_dump().get("ps_num")

    ps_num = ps_from_org or _extract_ps_num_from_any(src)

    # Try to find install text and video from common spots
    ret = src.get("retrieval") or {}
    install_text = (
        src.get("install_text")
        or ret.get("install_text")
        or ret.get("passage")
        or ret.get("top_passage")
        or ret.get("top_chunk")
        or src.get("text")
    )
    steps = src.get("steps") or ret.get("steps")
    if not steps:
        steps = _text_to_steps(install_text)

    video_url = (
        src.get("video_url")
        or ret.get("video_url")
        or (ret.get("videos", [{}])[0].get("url") if isinstance(ret.get("videos"), list) and ret.get("videos") else None)
    )

    # Optional difficulty/time if you surface them from RDS/RAG
    difficulty = src.get("difficulty") or ret.get("difficulty") or None
    time_min = src.get("time_min") or ret.get("time_min") or None
    time_max = src.get("time_max") or ret.get("time_max") or None

    ctx = {
        "ps_num": ps_num,
        "product_url": src.get("product_url") or _fallback_url(ps_num),
        "difficulty": difficulty,
        "time_min": time_min,
        "time_max": time_max,
        "steps": steps,
        "tools": src.get("tools") or ret.get("tools"),
        "warnings": src.get("warnings") or ret.get("warnings") or ["Unplug the appliance before starting."],
        "video_url": video_url,
        "followups": ["Need compatibility or parts list for your model?"],
        "citations": src.get("citations") or ret.get("citations"),
    }

    # Minimal guarantee to satisfy schema
    if not ctx["ps_num"]:
        # last-resort: try to extract PS code from the request/retrieval text (e.g., 'PS123456')
        text_blobs = [install_text, json.dumps(src, ensure_ascii=False)]
        m = None
        for blob in text_blobs:
            if not blob:
                continue
            m = re.search(r"\bPS\d+\b", str(blob).upper())
            if m:
                ctx["ps_num"] = m.group(0)
                ctx["product_url"] = _fallback_url(ctx["ps_num"])
                break

    if not ctx["steps"] or not isinstance(ctx["steps"], list):
        ctx["steps"] = [{"order": 1, "text": "Disconnect power and water supply, then follow the provided guide to replace the part safely."}]

    return ctx


import re, json

PS_RE = re.compile(r"\bPS\d+\b", re.I)

def _find_last_ps_in_history(history):
    """
    Walk newest→oldest, try to recover a PS number from:
      - assistant payload JSON (previous reply string),
      - assistant plain text (regex),
      - user text (regex).
    Works regardless of your turn dict keys ('assistant' vs 'assistant_text').
    """
    if not history:
        return None

    for turn in reversed(history):
        # 1) assistant side
        for ak in ("assistant", "assistant_text", "reply", "bot"):
            blob = turn.get(ak)
            if not blob:
                continue
            # try JSON first (your assistant_text is a JSON string of the payload)
            try:
                payload = json.loads(blob)
                ps = (
                    payload.get("ps_num")
                    or (payload.get("product") or {}).get("ps_num")
                )
                if ps:
                    return str(ps).strip().upper()
            except Exception:
                # not JSON? fall through to regex
                pass
            m = PS_RE.search(str(blob))
            if m:
                return m.group(0).upper()

        # 2) user side
        for uk in ("user", "user_message", "message", "text"):
            ublob = turn.get(uk)
            if not ublob:
                continue
            m = PS_RE.search(str(ublob))
            if m:
                return m.group(0).upper()

    return None


def _inject_ps_into_org(org, ps):
    """
    Safely inject a recovered ps_num into organizer entities.
    """
    if not ps or not getattr(org, "entities", None):
        return org
    try:
        ents = org.entities.model_dump()
        if not ents.get("ps_num"):
            ents["ps_num"] = ps
            # rehydrate same pydantic class
            org.entities = org.entities.__class__(**ents)
    except Exception:
        pass
    return org



@app.post("/api/chat", response_model=ChatResponse)
def chat_endpoint(
    req: ChatRequest,
    response: Response,
    sid_cookie: Optional[str] = Cookie(None),
    sid_header: Optional[str] = Header(None, alias="X-Session-Id"),
):
    """
    1) Session: issue/read SID, load history
    2) Intent: classify with context; if needs clarification, reply immediately
    3) Routing: call handler based on intent; store history
    """
    try:
        # ---- (1) session management
        sid = get_or_create_session_id(response, sid_cookie, sid_header)
        history = get_history(sid)

        text_lower = req.user_message.lower()
        if any(word in text_lower for word in UNSUPPORTED_APPLIANCES):
            msg = (
                "I can currently help only with **Dishwasher** and **Refrigerator** parts, "
                "installation, and troubleshooting. "
                "Please ask about those appliances!"
            )
            history = append_exchange(history, req.user_message, msg)
            save_history(sid, history)
            return ChatResponse(
                reply=msg,
                intent="unsupported",
                entities={},
                needs_clarification=False,
            )

        # ---- (2) intent step
        org: OrganizerResult = run_intent_step(req.user_message, history)

        if org.needs_clarification:
            assistant_text = org.clarification_question or "Can you clarify?"
            history = append_exchange(history, req.user_message, assistant_text)
            save_history(sid, history)
            return ChatResponse(
                reply=assistant_text,
                intent=org.intent.value if hasattr(org.intent, "value") else str(org.intent),
                entities=org.entities.model_dump(),
                needs_clarification=True,
            )

        # ---- (3) routing: choose handler based on intent
        intent_val = org.intent.value if hasattr(org.intent, "value") else str(org.intent)
        intent_val = intent_val.lower().strip()

        #
        # Helper: coerce handler output (str | dict) to dict
        #
        def _as_dict(x):
            # Accept dict, JSON string, or any object → dict
            if isinstance(x, dict):
                return _de_decimalize(x)
            # If handler returned a JSON string
            try:
                import json
                parsed = json.loads(x)
                return _de_decimalize(parsed)
            except Exception:
                # Last resort: wrap raw text
                return {"text": _de_decimalize(x)}

        #
        # Helper: build product context from your handler output
        # EXPECTED minimal keys in result: ps_num, product_url (or we’ll let orchestrator fallback),
        # name, price (value/display), availability, availability_display, install.{difficulty,time_min,time_max}, image_url, video_url
        #
        def _make_product_context(result_dict):
            # If your handler already returns in the right shape, this is a pass-through.
            # Otherwise, map your keys to the expected ones here.
            product = result_dict.get("product") or result_dict  # accept either style
            return {"product": product}

        #
        # Helper: build compatibility context
        #
        def _make_compat_context(result_dict):
            return result_dict  # your handle_compatibility should already have the fields we described

        #
        # Helper: build troubleshooting context
        #
        def _make_ts_context(result_dict):
            return result_dict  # should include symptom, steps[], related_parts[], video_urls[], etc.

        #
        # Helper: build install context
        #
        def _make_install_context(result_dict):
            return result_dict  # should include ps_num, product_url?, steps[], difficulty/time, video_url?

        # ==== INTENT SWITCH ====

        if intent_val == "product_info":

            try:
                ps_from_org = org.entities.model_dump().get("ps_num")
            except Exception:
                ps_from_org = None

            if not ps_from_org:
                # 1) try current user text
                m = PS_RE.search(req.user_message.upper())
                recovered_ps = m.group(0) if m else None
                # 2) else try history (previous assistant/user turns)
                if not recovered_ps:
                    recovered_ps = _find_last_ps_in_history(history)

                if recovered_ps:
                    org = _inject_ps_into_org(org, recovered_ps)

            # Your existing product handler (kept) → returns raw data we convert to context
            raw = handle_product_info(req.user_message, org)
            result = _as_dict(raw)

            ctx = _map_product_for_llm(result)

            # If mapper still couldn't find ps_num, force-fill from org/history now
            if not (ctx.get("product") or {}).get("ps_num"):
                fallback_ps = None
                try:
                    fallback_ps = org.entities.model_dump().get("ps_num")
                except Exception:
                    pass
                if not fallback_ps:
                    last_ps = _find_last_ps_in_history(history)
                    if last_ps:
                        fallback_ps = last_ps

                if fallback_ps:
                    ctx.setdefault("product", {})["ps_num"] = fallback_ps
                    ctx["product"].setdefault("product_url", f"https://www.partselect.com/{fallback_ps}.htm")


            # subtype decision (optional heuristic or use your organizer slots)
            requested_attr = None
            ent = getattr(org, "entities", None)
            if ent and hasattr(ent, "requested_attribute"):
                requested_attr = ent.requested_attribute
            else:
                if any(k in text_lower for k in ["price", "cost", "how much"]):
                    requested_attr = "price"
                elif any(k in text_lower for k in ["in stock", "availability", "stock"]):
                    requested_attr = "availability"

            if requested_attr:
                ctx["requested_attribute"] = requested_attr
                llm_payload = llm_product_info_attribute(ctx)
            else:
                llm_payload = llm_product_info_generic(ctx)

            assistant_text = json.dumps(llm_payload, ensure_ascii=False)

        elif intent_val in ("install", "installation"):
            raw = handle_install(req.user_message, org)
            result = _as_dict(raw)
            ctx = _map_install_for_llm(result, org)       # <-- NEW: builds ps_num + steps + url, etc.
            llm_payload = llm_install(ctx)
            assistant_text = json.dumps(llm_payload, ensure_ascii=False)

        elif intent_val in ("troubleshoot", "troubleshooting"):
            raw = handle_troubleshoot(req.user_message, org)
            result = _as_dict(raw)
            ctx = _map_troubleshoot_for_llm(result, org)      # <-- use troubleshooting mapper
            llm_payload = llm_troubleshooting(ctx)            # <-- call TROUBLESHOOTING, not install
            assistant_text = json.dumps(llm_payload, ensure_ascii=False)

        elif intent_val == "compatibility":
            raw = handle_compatibility(req.user_message, org)
            result = _as_dict(raw)
            ctx = _map_compat_for_llm(result, org)             # <-- NEW: build required fields
            llm_payload = llm_compatibility(ctx)
            assistant_text = json.dumps(llm_payload, ensure_ascii=False)

        else:
            # unchanged for 'other'
            assistant_text = handle_other(req.user_message, org)

        # ---- (4) persist history
        history = append_exchange(history, req.user_message, assistant_text)
        save_history(sid, history)

        # ---- (5) return
        return ChatResponse(
            reply=assistant_text,
            intent=intent_val,
            entities=org.entities.model_dump(),
            needs_clarification=False,
        )

    except Exception as e:
        tb = traceback.format_exc()
        logger.exception("Chat endpoint error: %s\n%s", e, tb)
        # bubble full details back to client during dev
        raise HTTPException(status_code=500, detail={"error": str(e), "traceback": tb})
