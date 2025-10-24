from pydantic import BaseModel, AnyUrl
from typing import Optional, List, Literal

Verdict = Literal["compatible", "incompatible", "unknown"]

class AlternativePart(BaseModel):
    ps_num: str
    name: Optional[str] = None
    product_url: Optional[AnyUrl] = None
    why: Optional[str] = None

class CompatibilityPayload(BaseModel):
    subject_ps_num: Optional[str] = None
    product_url: Optional[AnyUrl] = None
    model: dict  # {"number": str|None, "brand": str|None}
    verdict: Verdict
    reason: Optional[str] = None
    models_considered: List[str] = []
    alternatives: List[AlternativePart] = []
    followups: Optional[List[str]] = None
    citations: Optional[List[dict]] = None
