# llm/prompts_product_info.py
ACTION_SPEC = """
You are a routing assistant for a PartSelect product catalog. Choose ONE action that best satisfies the user request.
Return STRICT JSON with keys: action, confidence (0..1), slots (object), fields (array, optional).

Allowed actions:
1) get_product_by_ps        slots: { ps_num }
2) get_product_by_mpn       slots: { mp_num }
3) get_product_fields_by_ps slots: { ps_num } + fields[]
4) get_product_fields_by_mpn slots: { mp_num } + fields[]
5) list_models_for_ps       slots: { ps_num }
6) search_products          slots: { appliance?, manufacturer?, max_price?, keywords?, sort_by? (price|rating), limit? }
7) compare_products         slots: { ps_nums: [PS..., PS...] } + fields?[]
8) get_media_for_ps         slots: { ps_num, media_type: image|video|both }
9) get_link_for_ps          slots: { ps_num }
10) get_replaces_for_ps     slots: { ps_num }

Rules:
- Prefer PS matches over MPN when both present.
- If 2+ PS numbers present, use compare_products.
- If a specific field is asked with a PS/MPN, use the corresponding get_product_fields_* action.
- For broad searches without identifiers, use search_products and include keywords.
- If user asks for video/image for a PS, use get_media_for_ps and set media_type.
- Confidence is your scalar certainty. If unsure between two adjacent actions, pick the most specific and lower confidence.
"""

FEW_SHOTS = [
    {
        "user": "What's the price and availability of PS12745538?",
        "json": {
            "action": "get_product_fields_by_ps",
            "confidence": 0.93,
            "slots": {"ps_num": "PS12745538"},
            "fields": ["price", "availability"]
        }
    },
    {
        "user": "Show Whirlpool dishwasher lower rack wheel under $20",
        "json": {
            "action": "search_products",
            "confidence": 0.86,
            "slots": {
                "appliance": "Dishwasher",
                "manufacturer": "Whirlpool",
                "max_price": 20.0,
                "keywords": "lower rack wheel",
                "sort_by": "rating",
                "limit": 5
            }
        }
    },
    {
        "user": "Compare PS3406971 and PS11738537",
        "json": {
            "action": "compare_products",
            "confidence": 0.91,
            "slots": {"ps_nums": ["PS3406971", "PS11738537"]},
            "fields": ["price", "availability", "installation_time", "installation_complexity", "rating_value"]
        }
    },
    {
        "user": "Do you have the install video for PS3406971?",
        "json": {
            "action": "get_media_for_ps",
            "confidence": 0.9,
            "slots": {"ps_num": "PS3406971", "media_type": "video"}
        }
    }
]
