from enum import Enum
from typing import Optional, Dict
from pydantic import BaseModel, Field

class Intent(str, Enum):
    install = "install"
    compatibility = "compatibility"
    troubleshoot = "troubleshoot"
    product_info = "product_info"
    other = "other"

class Entities(BaseModel):
    ps_num: Optional[str] = None           # e.g., "PS11752778"
    model_number: Optional[str] = None     # e.g., "WDT780SAEM1"
    appliance: Optional[str] = None        # "dishwasher" | "refrigerator"
    brand: Optional[str] = None            # free text (optional)
    symptom: Optional[str] = None          # short phrase (optional)
    extra: Dict[str, str] = Field(default_factory=dict)

class OrganizerResult(BaseModel):
    intent: Intent
    entities: Entities
    confidence: float = 0.0
    needs_clarification: bool = False
    clarification_question: Optional[str] = None

class ChatRequest(BaseModel):
    user_message: str

class ChatResponse(BaseModel):
    reply: str
    intent: str
    entities: dict
    needs_clarification: bool