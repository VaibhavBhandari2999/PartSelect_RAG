# app/search/pinecone_search.py
import os
from typing import List, Dict, Optional, Tuple
from pinecone import Pinecone
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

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

def _title_case(s: str) -> str:
    # your 'symptom' in chunks.jsonl is capitalized words, e.g., "Not Cleaning Properly"
    return " ".join(w.capitalize() for w in s.strip().split())

def _filter_for(intent: str, symptom_hint: Optional[str]) -> Dict:
    """
    Intent-aware filter based on your actual metadata.
    - troubleshoot -> source == "repairs" (+ optional symptom equality)
    - install      -> source == "articles"
    """
    flt: Dict = {}
    it = intent.lower()
    if it.startswith("trouble"):
        flt["source"] = {"$eq": "repairs"}
        if symptom_hint:
            # equality match to how it's stored in your chunks
            flt["symptom"] = {"$eq": _title_case(symptom_hint)}
    elif it.startswith("install"):
        flt["source"] = {"$eq": "articles"}
    else:
        # fallback: only installation/troubleshoot sources
        flt["source"] = {"$in": ["repairs", "articles"]}
    return flt

# def pinecone_retrieve(
#     query_text: str,
#     intent: str,
#     *,
#     top_k: int = 8,
#     symptom: Optional[str] = None,
#     return_vectors: bool = False,
#     return_query_vector: bool = False,
# ) -> Dict:
#     """
#     Pure retrieval (no LLM composition).
#     Returns:
#     {
#       "query": "...",
#       "intent": "...",
#       "query_vector": [...],      # iff return_query_vector=True
#       "hits": [
#         {
#           "id": "<pinecone-id>",
#           "score": float,
#           "vector": [...],        # iff return_vectors=True
#           "text": "<chunk text>",
#           "metadata": {
#             "source": "repairs"|"articles"|"products",
#             "symptom": "...",     # only on 'repairs'
#             "title": "...",
#             "url": "...",         # present on 'articles'
#             "ps_num": "...",      # only on 'products'
#             ...
#           }
#         }, ...
#       ]
#     }
#     """
#     llm, index = _clients()
#     qvec = _embed(llm, query_text)
#     flt = _filter_for(intent=intent, symptom_hint=symptom)

#     res = index.query(
#         vector=qvec,
#         top_k=top_k,
#         include_values=return_vectors,
#         include_metadata=True,
#         filter=flt,
#     )

#     hits: List[Dict] = []
#     for m in (res.matches or []):
#         md = m.metadata or {}
#         hits.append({
#             "id": m.id,
#             "score": m.score,
#             "vector": (m.values if return_vectors else None),
#             "text": md.get("text") or "",
#             "metadata": md,
#         })

#     out: Dict = {
#         "query": query_text,
#         "intent": intent,
#         "hits": hits,
#     }
#     if return_query_vector:
#         out["query_vector"] = qvec
#     return out

def pinecone_retrieve(
    query_text: str,
    intent: str,
    *,
    top_k: int = 8,
    symptom: Optional[str] = None,      # kept for signature compatibility, unused now
    return_vectors: bool = False,
    return_query_vector: bool = False,
) -> Dict:
    """
    Pure semantic retrieval: NO metadata filters. Always searches the entire index.
    Returns top_k matches by vector similarity only.
    """
    llm, index = _clients()
    qvec = _embed(llm, query_text)

    res = index.query(
        vector=qvec,
        top_k=top_k,
        include_values=return_vectors,
        include_metadata=True,
        filter=None,  # <-- no filters
    )

    hits: List[Dict] = []
    for m in (res.matches or []):
        md = m.metadata or {}
        hits.append({
            "id": m.id,
            "score": m.score,
            "vector": (m.values if return_vectors else None),
            "text": md.get("text") or "",
            "metadata": md,
        })

    out: Dict = {
        "query": query_text,
        "intent": intent,
        "hits": hits,
        "debug": {
            "pass": "no-filter",
            "used_filter": None,
            "symptom_input": symptom,
        },
    }
    if return_query_vector:
        out["query_vector"] = qvec
    return out
