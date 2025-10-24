from typing import Dict, Any, Optional

from app.response_schemas.envelope import Envelope
from app.response_schemas.product_info import ProductInfoGeneric, ProductInfoAttribute
from app.response_schemas.compatibility import CompatibilityPayload
from app.response_schemas.troubleshooting import TroubleshootingPayload
from app.response_schemas.install import InstallPayload

from app.llm.deepseek_client import chat_json
from app.llm import prompts
from app.validators import try_models


def _call_llm(intent: str, sub_intent: Optional[str], context: Dict[str, Any]) -> str:
    system = prompts.SYSTEM_RULES
    if intent == "product_info" and sub_intent == "generic":
        user = prompts.product_info_generic_prompt(context)
    elif intent == "product_info" and sub_intent == "attribute":
        user = prompts.product_info_attribute_prompt(context)
    elif intent == "compatibility":
        user = prompts.compatibility_prompt(context)
    elif intent == "troubleshooting":
        user = prompts.troubleshooting_prompt(context)
    elif intent == "install":
        user = prompts.install_prompt(context)
    else:
        raise ValueError(f"Unknown intent {intent}:{sub_intent}")

    resp = chat_json(system=system, user=user)
    return resp["raw"]


# Public entrypoints (context comes from your existing flow)
def product_info_generic(context: Dict[str, Any]) -> dict:
    raw = _call_llm("product_info", "generic", context)
    try:
        obj = try_models(raw, [ProductInfoGeneric])
    except Exception:
        # deterministic fallback = just echo the context into schema
        obj = ProductInfoGeneric.model_validate({"product": context["product"]})
    env = Envelope(intent="product_info", status="ok", confidence=0.9, sub_intent="generic")
    return {**env.model_dump(mode="json"), **obj.model_dump(mode="json")}

def product_info_attribute(context: Dict[str, Any]) -> dict:
    raw = _call_llm("product_info", "attribute", context)
    try:
        obj = try_models(raw, [ProductInfoAttribute])
    except Exception:
        # fallback: build minimal attribute reply from context
        fallback = {
            "ps_num": context["product"]["ps_num"],
            "requested_attribute": context.get("requested_attribute", "price"),
            "value": context["product"].get("price", {}).get("value"),
            "display": context["product"].get("price", {}).get("display"),
            "units": "USD" if context["product"].get("price", {}).get("value") is not None else None,
            "product_url": context["product"].get("product_url"),
            "context_note": "Here’s what I found from the catalog.",
            "followups": ["See full details?"],
            "citations": [{"id": context["product"]["ps_num"], "source": "rds", "url": context["product"].get("product_url")}],
        }
        obj = ProductInfoAttribute.model_validate(fallback)
    env = Envelope(intent="product_info", status="ok", confidence=0.9, sub_intent="attribute")
    return {**env.model_dump(mode="json"), **obj.model_dump(mode="json")}

def compatibility(context: Dict[str, Any]) -> dict:
    raw = _call_llm("compatibility", None, context)
    try:
        obj = try_models(raw, [CompatibilityPayload])
    except Exception:
        obj = CompatibilityPayload.model_validate(context)
    env = Envelope(intent="compatibility", status="ok", confidence=0.9)
    return {**env.model_dump(mode="json"), **obj.model_dump(mode="json")}

def troubleshooting(context: Dict[str, Any]) -> dict:
    raw = _call_llm("troubleshooting", None, context)
    try:
        obj = try_models(raw, [TroubleshootingPayload])
    except Exception:
        obj = TroubleshootingPayload.model_validate(context)
    env = Envelope(intent="troubleshooting", status="ok", confidence=0.85)
    return {**env.model_dump(mode="json"), **obj.model_dump(mode="json")}

def install(context: Dict[str, Any]) -> dict:
    raw = _call_llm("install", None, context)
    try:
        obj = try_models(raw, [InstallPayload])
    except Exception:
        obj = InstallPayload.model_validate(context)
    env = Envelope(intent="install", status="ok", confidence=0.85)
    return {**env.model_dump(mode="json"), **obj.model_dump(mode="json")}
