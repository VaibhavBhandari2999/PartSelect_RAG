# app/search/pinecone_search.py
import os
from typing import List, Dict, Optional, Tuple
from pinecone import Pinecone
from openai import OpenAI

EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-small")
PINECONE_INDEX = os.getenv("PINECONE_INDEX", "parts-help")

def _clients() -> Tuple[OpenAI, "pinecone.Index"]:
    pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
    index = pc.Index(PINECONE_INDEX)
    llm = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    return llm, index

def _embed(llm: OpenAI, text: str) -> List[float]:
    resp = llm.embeddings.create(model=EMBED_MODEL, input=[text])
    return resp.data[0].embedding

def _filter_for(intent: str, appliance: Optional[str], symptom: Optional[str]) -> Dict:
    flt: Dict = {}
    if intent in ("install", "installation"):
        flt["doc_type"] = {"$eq": "install"}
    elif intent in ("troubleshoot", "troubleshooting"):
        flt["doc_type"] = {"$eq": "troubleshoot"}
    else:
        flt["doc_type"] = {"$in": ["install", "troubleshoot"]}

    if appliance:
        flt["appliance"] = {"$eq": appliance.lower()}
    if symptom:
        flt["symptoms"] = {"$contains": symptom.lower()}
    return flt

def pinecone_retrieve(
    query_text: str,
    intent: str,
    *,
    top_k: int = 8,
    appliance: Optional[str] = None,
    symptom: Optional[str] = None,
    return_vectors: bool = False,
    return_query_vector: bool = False,
) -> Dict:
    """
    Pure retrieval: returns raw chunks and metadata (no LLM answer).
    Structure:
    {
      "query": "...",
      "intent": "install" | "troubleshoot",
      "query_vector": [..]            # only if return_query_vector=True
      "hits": [
        {
          "id": "<pinecone-id>",
          "score": 0.87,
          "vector": [..],             # only if return_vectors=True
          "text": "...chunk text...",
          "metadata": { ... }         # e.g., url, title, appliance, doc_type, symptoms
        },
        ...
      ]
    }
    """
    llm, index = _clients()
    qvec = _embed(llm, query_text)
    flt = _filter_for(intent=intent, appliance=appliance, symptom=symptom)

    res = index.query(
        vector=qvec,
        top_k=top_k,
        include_values=return_vectors,
        include_metadata=True,
        filter=flt,
    )

    hits: List[Dict] = []
    for m in (res.matches or []):
        md = m.metadata or {}
        hits.append({
            "id": m.id,
            "score": m.score,
            "vector": (m.values if return_vectors else None),
            "text": md.get("text") or md.get("chunk") or "",
            "metadata": md,
        })

    out: Dict = {
        "query": query_text,
        "intent": intent,
        "hits": hits,
    }
    if return_query_vector:
        out["query_vector"] = qvec
    return out
