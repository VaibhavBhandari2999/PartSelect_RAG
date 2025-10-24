from pydantic import BaseModel, Field
from typing import Literal, Optional

Intent = Literal["product_info", "compatibility", "troubleshooting", "install"]
Status = Literal["ok", "not_found", "needs_clarification", "error"]

class Envelope(BaseModel):
    version: str = Field(default="1.0")
    intent: Intent
    status: Status = "ok"
    confidence: float = Field(ge=0.0, le=1.0, default=0.0)
    # only for product_info
    sub_intent: Optional[Literal["generic", "attribute"]] = None
