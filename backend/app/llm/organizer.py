import os, json, re
from typing import Optional, List
from openai import OpenAI
from app.schemas import Intent, Entities, OrganizerResult
from dotenv import load_dotenv

load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_TOOL_MODEL = os.getenv("OPENAI_TOOL_MODEL", "gpt-4o-mini")

# restrict to exactly these two
SUPPORTED_APPLIANCES = {"dishwasher", "refrigerator"}

_PS_RE = re.compile(r"\bPS\d{3,10}\b", re.IGNORECASE)
# crude model # guesser (skip pure words and PS ids)
_MODEL_RE = re.compile(r"\b(?!PS\d+\b)[A-Z0-9-]{4,}\b", re.IGNORECASE)

from app.llm.prompts import SYSTEM_ORGANIZER, FEWSHOTS

_client: Optional[OpenAI] = None
def _client_once() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=OPENAI_API_KEY)
    return _client

def _heuristics(text: str) -> Entities:
    up = text.upper()
    low = text.lower()

    ps = None
    m = _PS_RE.search(up)
    if m:
        ps = m.group(0).upper()

    model = None
    for tok in _MODEL_RE.findall(up):
        if tok.startswith("PS"):
            continue
        if tok in {"DISHWASHER","REFRIGERATOR","FRIDGE"}:
            continue
        model = tok
        break

    appliance = None
    if "dishwasher" in low:
        appliance = "dishwasher"
    elif "refrigerator" in low or "fridge" in low:
        appliance = "refrigerator"

    return Entities(ps_num=ps, model_number=model, appliance=appliance)

def _extract_entities_from_history(conversation_history: List[dict]) -> Entities:
    """
    Pull the most likely ps_num, model_number, and appliance from prior user turns.
    Non-destructive: only fills fields if not already present.
    """
    ents = Entities()
    for msg in conversation_history:
        if msg.get("role") != "user":
            continue
        up = msg["content"].upper()
        low = msg["content"].lower()

        # PS number
        m = _PS_RE.search(up)
        if m and not ents.ps_num:
            ents.ps_num = m.group(0).upper()

        # Model number (must contain both a letter and a digit, ignore obvious stopwords)
        for tok in _MODEL_RE.findall(up):
            if tok.startswith("PS"):
                continue
            if tok in {"DISHWASHER", "REFRIGERATOR", "FRIDGE"}:
                continue
            if not ents.model_number:
                ents.model_number = tok
                break

        # Appliance keyword
        if not ents.appliance:
            if "dishwasher" in low:
                ents.appliance = "dishwasher"
            elif "refrigerator" in low or "fridge" in low:
                ents.appliance = "refrigerator"

    return ents

def _post_rule_clarification(intent: Intent, ent: Entities) -> Optional[str]:
    """Return a single clarifying question when a critical entity is missing."""
    if intent == Intent.compatibility:
        if not ent.ps_num and not ent.model_number:
            return "Which part number and exact model number are you asking about?"
        if not ent.ps_num:
            return "What is the PartSelect part number (e.g., PS11752778)?"
        if not ent.model_number:
            return "What is your appliance's exact model number from the rating tag?"
        # optional: if appliance missing, ask lightly
        if not ent.appliance:
            return "Is this for a dishwasher or a refrigerator?"
    elif intent == Intent.install:
        if not ent.ps_num:
            return "What is the PartSelect part number you want to install (e.g., PS3406971)?"
        if not ent.appliance:
            return "Is the part for a dishwasher or a refrigerator?"
    elif intent == Intent.troubleshoot:
        if not ent.appliance:
            return "Is the issue with a dishwasher or a refrigerator?"
        if not ent.symptom:
            return "Briefly describe the symptom (e.g., 'ice maker not working')."
    elif intent == Intent.product_info:
        if not ent.ps_num:
            return "What is the PartSelect part number you want details for?"
    return None

def classify_intent_with_context(user_text: str, conversation_history: List[dict]) -> OrganizerResult:

    # 1) Build compact transcript (last 6 turns total is plenty)
    transcript_parts = []
    for m in conversation_history[-6:]:
        role = m.get("role")
        content = m.get("content", "")
        if role == "user":
            transcript_parts.append(f"User: {content}")
        elif role == "assistant":
            transcript_parts.append(f"Assistant: {content}")

    if transcript_parts:
        contextual_text = "Previous conversation:\n" + "\n".join(transcript_parts) + f"\n\nCurrent message: {user_text}"
    else:
        contextual_text = user_text

    # 2) Ask the original (stateless) classifier to parse the context-packed input
    org = classify_intent(contextual_text)

    # 3) If we’re in a clarification flow, try to fill missing bits from history
    if org.needs_clarification:
        hist_ents = _extract_entities_from_history(conversation_history)
        merged = Entities(
            ps_num=org.entities.ps_num or hist_ents.ps_num,
            model_number=org.entities.model_number or hist_ents.model_number,
            appliance=org.entities.appliance or hist_ents.appliance,
            brand=org.entities.brand or None,
            symptom=org.entities.symptom or None,
            extra={**(hist_ents.extra or {}), **(org.entities.extra or {})},
        )
        org.entities = merged

        # 4) Post-rule check using your same rules to see if we still need a question
        q = _post_rule_clarification(org.intent, merged)
        if q is None:
            org.needs_clarification = False
            org.clarification_question = None
        else:
            org.needs_clarification = True
            org.clarification_question = q

    return org

def classify_intent(user_text: str) -> OrganizerResult:

    client = _client_once()

    # light pre-extract to reduce LLM load
    heur = _heuristics(user_text)

    tool_schema = [{
        "type": "function",
        "function": {
            "name": "submit_intent",
            "description": "Return detected intent, entities, confidence, and whether a clarification question is needed.",
            "parameters": {
                "type": "object",
                "properties": {
                    "intent": {"type": "string", "enum": [i.value for i in Intent]},
                    "entities": {
                        "type": "object",
                        "properties": {
                            "ps_num": {"type": ["string","null"]},
                            "model_number": {"type": ["string","null"]},
                            "appliance": {"type": ["string","null"]},
                            "brand": {"type": ["string","null"]},
                            "symptom": {"type": ["string","null"]},
                            "extra": {"type": "object"}
                        },
                        "required": []
                    },
                    "confidence": {"type": "number"},
                    "needs_clarification": {"type": "boolean"},
                    "clarification_question": {"type": ["string","null"]}
                },
                "required": ["intent","entities","confidence","needs_clarification"]
            }
        }
    }]

    messages = [{"role": "system", "content": SYSTEM_ORGANIZER}]
    messages += FEWSHOTS
    if any([heur.ps_num, heur.model_number, heur.appliance]):
        messages.append({"role": "system", "content": f"Heuristic pre-extract: {heur.model_dump()} "})
    messages.append({"role": "user", "content": user_text})

    resp = client.chat.completions.create(
        model=OPENAI_TOOL_MODEL,
        messages=messages,
        tools=tool_schema,
        tool_choice="auto",
        temperature=0.0,
    )

    msg = resp.choices[0].message
    # default fallbacks
    intent = Intent.other
    entities = heur
    confidence = 0.4
    needs = False
    question = None


    if msg.tool_calls:
        args_json = msg.tool_calls[0].function.arguments
        try:
            parsed = json.loads(args_json)
            # map fields
            intent = Intent(parsed.get("intent", "other"))
            ent_in = parsed.get("entities") or {}
            # merge with heuristics where missing
            ent = Entities(
                ps_num=(ent_in.get("ps_num") or entities.ps_num),
                model_number=(ent_in.get("model_number") or entities.model_number),
                appliance=(ent_in.get("appliance") or entities.appliance),
                brand=ent_in.get("brand") or None,
                symptom=ent_in.get("symptom") or None,
                extra=ent_in.get("extra") or {},
            )
            entities = ent
            confidence = float(parsed.get("confidence", confidence))
            needs = bool(parsed.get("needs_clarification", False))
            question = parsed.get("clarification_question")
        except Exception:
            pass

    # Normalize appliance strictly to supported set
    if entities.appliance and entities.appliance.lower() not in SUPPORTED_APPLIANCES:
        entities.appliance = None

    # Our post-rule pass (ensures exactly one crisp question when needed)
    if not needs:
        auto_q = _post_rule_clarification(intent, entities)
        if auto_q:
            needs = True
            question = auto_q
    
    low_text = user_text.lower()
    if intent == Intent.other:
        if any(word in low_text for word in ["price", "cost", "in stock", "availability", "details", "part", "show me"]):
            intent = Intent.product_info
        
        if any(word in low_text for word in ["compatible", "compatible with", "compatibility"]):
            intent = Intent.compatibility
        
        

    return OrganizerResult(
        intent=intent,
        entities=entities,
        confidence=confidence,
        needs_clarification=needs,
        clarification_question=question
    )