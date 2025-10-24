from pydantic import BaseModel, AnyUrl
from typing import Optional, List, Literal

class InstallStep(BaseModel):
    order: int
    text: str

class InstallPayload(BaseModel):
    ps_num: str
    product_url: Optional[AnyUrl] = None
    difficulty: Optional[Literal["Really Easy", "Very Easy", "Easy", "Moderate", "Hard"]] = None
    time_min: Optional[int] = None
    time_max: Optional[int] = None
    steps: List[InstallStep]
    tools: Optional[List[str]] = None
    warnings: Optional[List[str]] = None
    video_url: Optional[AnyUrl] = None
    followups: Optional[List[str]] = None
    citations: Optional[List[dict]] = None
