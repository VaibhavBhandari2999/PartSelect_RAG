# app/llm/product_info_controller.py
from typing import Dict, Any, Optional, List
from app.services.normalize import (
    detect_ps_nums, detect_mpn, detect_fields, detect_media_type,
    detect_filters, extract_keywords
)
from app.llm.router_product_info import llm_choose_action
from app.services.product_info_actions import run_product_info_action


def _deterministic_route(user_text: str) -> Optional[Dict[str, Any]]:
    ps = detect_ps_nums(user_text)
    mpn = detect_mpn(user_text) if not ps else None
    # fields = detect_fields(user_text)
    # filters = detect_filters(user_text)
    # media_type = detect_media_type(user_text)

    if len(ps) >= 2:
        return {
            "action": "compare_products",
            "confidence": 0.99,
            "slots": {"ps_nums": ps[:3]},
            "fields": None
        }

    if ps:
        return {"action": "get_product_by_ps", "confidence": 0.95, "slots": {"ps_num": ps[0]}}
    if mpn:
        return {"action": "get_product_by_mpn", "confidence": 0.9, "slots": {"mp_num": mpn}}

    # fallback to search when no IDs
    filters = detect_filters(user_text)
    kw = extract_keywords(user_text, [], None) if user_text.strip() else ""
    slots = {**(filters or {})}
    if kw:
        slots["keywords"] = kw
    slots.setdefault("limit", 5)
    return {"action": "search_products", "confidence": 0.7, "slots": slots}


def handle_product_info_sync(user_text: str, llm_client, llm_model: str = "gpt-4o-mini") -> Dict[str, Any]:
    route = _deterministic_route(user_text)
    if route and route["confidence"] >= 0.75:
        return run_product_info_action(route)
    chosen = llm_choose_action(user_text, client=llm_client, model=llm_model).model_dump()
    return run_product_info_action(chosen)
