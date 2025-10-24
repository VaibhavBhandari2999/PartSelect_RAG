# app/services/compat_service.py
import json
from typing import Optional, Dict, Any
from app.repos.compat_repo import resolve_ps_num, get_models_for_product, get_products_for_model, check_compat

def compatibility_lookup(ps_num_in: Optional[str], model_number: Optional[str], brand: Optional[str]) -> Dict[str, Any]:
    """
    Core orchestration:
      - resolve PS number if MPN/alias provided
      - branch:
          a) if PS+Model present -> boolean compatibility
          b) if PS only -> return list of compatible models
          c) if Model only -> return list of compatible PS parts
    Returns a dict (the handler will json.dumps it).
    """
    ps_num = resolve_ps_num(ps_num_in) if ps_num_in else None
    model = (model_number or "").strip()
    brand = (brand or "").strip() or None

    if model and not any(c.isdigit() for c in model):
        model = ""
    
    print("----")
    print(ps_num)
    print(model)

    result: Dict[str, Any] = {
        "input": {"ps_num": ps_num_in, "resolved_ps_num": ps_num, "model_number": model_number, "brand": brand},
        "result": None
    }

    # (a) Both given -> yes/no
    if ps_num and model:
        is_ok, model_id = check_compat(ps_num, model, brand=brand)
        result["result"] = {
            "type": "check",
            "compatible": bool(is_ok),
            "model_id": model_id
        }
        return result

    # (b) Only PS given -> list models
    if ps_num and not model:
        models = get_models_for_product(ps_num)
        result["result"] = {
            "type": "models_for_product",
            "count": len(models),
            "models": models
        }
        return result

    # (c) Only Model given -> list products
    if (not ps_num) and model:
        prods = get_products_for_model(model, brand=brand)
        result["result"] = {
            "type": "products_for_model",
            "count": len(prods),
            "products": prods
        }
        return result

    # (d) Nothing usable
    result["result"] = {"type": "error", "message": "Please provide a PartSelect PS number (or MPN) and/or a model number."}
    return result

def format_compat_response_as_string(payload: Dict[str, Any]) -> str:
    """
    For now we return a JSON string (to match your current handler style).
    """
    return json.dumps(payload, ensure_ascii=False)
