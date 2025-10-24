# # app/services/product_info_actions.py
# from typing import Dict, Any, List, Optional
# from app.repos import product_repo as repo

# def _project_fields(record: Dict[str, Any], fields: Optional[List[str]]) -> Dict[str, Any]:
#     if not record:
#         return {}
#     if not fields:
#         return record
#     return {k: record.get(k) for k in fields}

# def run_product_info_action(route: Dict[str, Any]) -> Dict[str, Any]:
#     action = route["action"]
#     slots = route.get("slots", {})
#     fields = route.get("fields")

#     if action == "get_product_by_ps":
#         rec = repo.fetch_one_product_by_ps(slots["ps_num"])
#         if not rec:
#             return {"type": "error", "data": {"message": f"Part {slots['ps_num']} not found."}}
#         return {"type": "single", "data": rec, "next_suggestions": ["Check compatibility with your model?", "See installation steps?"]}

#     if action == "get_product_fields_by_ps":
#         rec = repo.fetch_one_product_by_ps(slots["ps_num"])
#         if not rec:
#             return {"type": "error", "data": {"message": f"Part {slots['ps_num']} not found."}}
#         return {"type": "fields", "data": _project_fields(rec, fields)}

#     if action == "get_product_by_mpn":
#         rec = repo.fetch_one_product_by_mpn(slots["mp_num"])
#         if not rec:
#             return {"type": "error", "data": {"message": f"MPN {slots['mp_num']} not found."}}
#         return {"type": "single", "data": rec, "next_suggestions": ["Want price & availability alerts?", "See compatible models?"]}

#     if action == "get_product_fields_by_mpn":
#         rec = repo.fetch_one_product_by_mpn(slots["mp_num"])
#         if not rec:
#             return {"type": "error", "data": {"message": f"MPN {slots['mp_num']} not found."}}
#         return {"type": "fields", "data": _project_fields(rec, fields)}

#     if action == "list_models_for_ps":
#         models = repo.fetch_models_for_ps(slots["ps_num"])
#         return {"type": "models", "data": models}

#     if action == "search_products":
#         res = repo.search_products(
#             appliance=slots.get("appliance"),
#             manufacturer=slots.get("manufacturer"),
#             keywords=slots.get("keywords"),
#             max_price=slots.get("max_price"),
#             sort_by=slots.get("sort_by"),
#             limit=slots.get("limit", 5),
#         )
#         return {"type": "list", "data": res}

#     if action == "compare_products":
#         ps_nums = slots.get("ps_nums", [])
#         recs = repo.fetch_many_by_ps(ps_nums)
#         order_map = {ps: i for i, ps in enumerate(ps_nums)}
#         recs.sort(key=lambda r: order_map.get(r["ps_num"], 10**9))
#         if fields:
#             recs = [{**{"ps_num": r["ps_num"], "name": r["name"]}, **_project_fields(r, fields)} for r in recs]
#         return {"type": "compare", "data": recs}

#     if action == "get_media_for_ps":
#         rec = repo.fetch_one_product_by_ps(slots["ps_num"])
#         if not rec:
#             return {"type": "error", "data": {"message": f"Part {slots['ps_num']} not found."}}
#         mt = slots.get("media_type", "both")
#         payload = {}
#         if mt in ("image", "both"):
#             payload["main_image"] = rec.get("main_image")
#         if mt in ("video", "both"):
#             payload["video_url"] = rec.get("video_url")
#         return {"type": "media", "data": payload}

#     if action == "get_link_for_ps":
#         rec = repo.fetch_one_product_by_ps(slots["ps_num"])
#         if not rec:
#             return {"type": "error", "data": {"message": f"Part {slots['ps_num']} not found."}}
#         return {"type": "link", "data": {"product_url": rec.get("product_url")}}

#     if action == "get_replaces_for_ps":
#         rec = repo.fetch_one_product_by_ps(slots["ps_num"])
#         if not rec:
#             return {"type": "error", "data": {"message": f"Part {slots['ps_num']} not found."}}
#         return {"type": "replaces", "data": {"raw": rec.get("description") or ""}}

#     return {"type": "error", "data": {"message": f"Unsupported action: {action}"}}

# app/services/product_info_actions.py
from typing import Dict, Any, List, Optional
from app.repos import products_repo as repo

def _map_full_product(rec: Dict[str, Any]) -> Dict[str, Any]:
    # rename & pass-through to match your desired keys exactly
    return {
        "product_url": rec.get("product_url"),
        "name": rec.get("name"),
        "price": rec.get("price"),
        "availability": rec.get("availability"),
        "partselect_number": rec.get("ps_num"),
        "manufacturer_part_number": rec.get("mp_num"),
        "manufacturer": rec.get("manufacturer"),
        "manufactured_for": rec.get("manufactured_for"),
        "description": rec.get("description"),
        # If you later add these as real columns, map them; for now they may be None
        "replaces": rec.get("replaces"),                    # or parse if you stored it there
        "video_url": rec.get("video_url"),
        "installation_complexity": rec.get("installation_complexity"),
        "installation_time": rec.get("installation_time"),
        "symptoms": rec.get("symptoms"),                    # only if you stored it
        "rating_value": rec.get("rating_value"),
        "rating_count": rec.get("rating_count"),
        "main_image": rec.get("main_image"),
    }

def run_product_info_action(route: Dict[str, Any]) -> Dict[str, Any]:
    action = route["action"]
    slots = route.get("slots", {})

    # --- PS/MPN: ALWAYS return full record ---
    if action in ("get_product_by_ps", "get_product_fields_by_ps", "get_media_for_ps", "get_link_for_ps"):
        rec = repo.fetch_one_product_by_ps(slots["ps_num"])
        if not rec:
            return {"type": "error", "data": {"message": f"Part {slots['ps_num']} not found."}}
        return {"type": "single", "data": _map_full_product(rec)}

    if action in ("get_product_by_mpn", "get_product_fields_by_mpn"):
        rec = repo.fetch_one_product_by_mpn(slots["mp_num"])
        if not rec:
            return {"type": "error", "data": {"message": f"MPN {slots['mp_num']} not found."}}
        return {"type": "single", "data": _map_full_product(rec)}

    # --- Models (ok to keep as list) ---
    if action == "list_models_for_ps":
        models = repo.fetch_models_for_ps(slots["ps_num"])
        return {"type": "models", "data": models}

    # --- Search (list; can be big) ---
    if action == "search_products":
        res = repo.search_products(
            appliance=slots.get("appliance"),
            manufacturer=slots.get("manufacturer"),
            keywords=slots.get("keywords"),
            max_price=slots.get("max_price"),
            sort_by=slots.get("sort_by"),
            limit=slots.get("limit", 5),
        )
        return {"type": "list", "data": res}

    # --- Compare: return full records (mapped) for each PS ---
    if action == "compare_products":
        ps_nums = slots.get("ps_nums", [])
        recs = repo.fetch_many_by_ps(ps_nums)
        order_map = {ps: i for i, ps in enumerate(ps_nums)}
        recs.sort(key=lambda r: order_map.get(r["ps_num"], 10**9))
        return {"type": "compare", "data": [_map_full_product(r) for r in recs]}

    # Optional: replaces as full record too (same behavior)
    if action == "get_replaces_for_ps":
        rec = repo.fetch_one_product_by_ps(slots["ps_num"])
        if not rec:
            return {"type": "error", "data": {"message": f"Part {slots['ps_num']} not found."}}
        return {"type": "single", "data": _map_full_product(rec)}

    return {"type": "error", "data": {"message": f"Unsupported action: {action}"}}
