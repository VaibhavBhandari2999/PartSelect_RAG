# app/llm/router_product_info.py
import json
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from app.llm.prompts_product_info import ACTION_SPEC, FEW_SHOTS

class RouteResult(BaseModel):
    action: str
    confidence: float = Field(ge=0.0, le=1.0)
    slots: Dict[str, Any] = Field(default_factory=dict)
    fields: Optional[List[str]] = None

def _build_prompt(user_text: str) -> str:
    parts = [ACTION_SPEC, "\nExamples (return JSON only):"]
    for ex in FEW_SHOTS:
        parts.append(f'User: {ex["user"]}\nJSON: {json.dumps(ex["json"], ensure_ascii=False)}')
    parts.append(f"\nUser: {user_text}\nJSON:")
    return "\n".join(parts)

def llm_choose_action(user_text: str, client, model: str = "gpt-4o-mini") -> RouteResult:
    prompt = _build_prompt(user_text)
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "Return strictly valid JSON. No markdown."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
        response_format={"type": "json_object"},
    )
    raw = resp.choices[0].message.content
    data = json.loads(raw)
    return RouteResult(**data)
