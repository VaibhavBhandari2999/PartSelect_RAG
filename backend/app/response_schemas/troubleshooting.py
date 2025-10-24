from pydantic import BaseModel, AnyUrl
from typing import Optional, List, Literal

class TS_Step(BaseModel):
    title: str
    detail: str

class TS_RelatedPart(BaseModel):
    ps_num: str
    name: Optional[str] = None
    product_url: Optional[AnyUrl] = None
    reason: Optional[str] = None

class TroubleshootingPayload(BaseModel):
    symptom: str
    summary: Optional[str] = None
    steps: List[TS_Step]
    tools: Optional[List[str]] = None
    severity: Optional[Literal["low", "medium", "high"]] = None
    time_minutes_estimate: Optional[int] = None
    related_parts: Optional[List[TS_RelatedPart]] = None
    video_urls: Optional[List[AnyUrl]] = None
    followups: Optional[List[str]] = None
    citations: Optional[List[dict]] = None
