import os
from typing import Dict, Any
from openai import OpenAI

MODEL = os.getenv("DEEPSEEK_MODEL")
TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.2"))
MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "800"))

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)

EXTRA_HEADERS = {
    "HTTP-Referer": os.getenv("OR_REFERER", ""),
    "X-Title": os.getenv("OR_TITLE", "InstaLily-CaseStudy"),
}

def chat_json(system: str, user: str) -> Dict[str, Any]:
    resp = client.chat.completions.create(
        model=MODEL,
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        extra_headers=EXTRA_HEADERS,
    )
    return {"raw": resp.choices[0].message.content}
