import os
from dotenv import load_dotenv
from openai import OpenAI
from pinecone import Pinecone, ServerlessSpec

load_dotenv()

def get_env(var, default=None, required=True):
    val = os.getenv(var, default)
    if required and val is None:
        raise ValueError(f"Missing required env var: {var}")
    return val

def get_llm_client():
    """
    Use OpenRouter with DeepSeek models for chat/completions.
    Requires:
      - OPENROUTER_API_KEY
      - (optional) OR_REFERER, OR_TITLE for OpenRouter headers
    """
    api_key = get_env("OPENROUTER_API_KEY")
    base_url = "https://openrouter.ai/api/v1"
    headers = {}
    referer = os.getenv("OR_REFERER")      # e.g. your project/site URL
    title   = os.getenv("OR_TITLE", "Instalily Case Study")
    if referer: headers["HTTP-Referer"] = referer
    if title:   headers["X-Title"] = title

    # This is still the OpenAI SDK, just pointed at OpenRouter
    return OpenAI(api_key=api_key, base_url=base_url, default_headers=headers)

def get_embed_client():
    """
    Use OpenAI for embeddings (text-embedding-3-small).
    Requires:
      - OPENAI_API_KEY
    Do NOT set OPENAI_BASE_URL here (leave default).
    """
    return OpenAI(api_key=get_env("OPENAI_API_KEY"))

def get_pinecone_index():
    pc = Pinecone(api_key=get_env("PINECONE_API_KEY"))
    index_name = get_env("PINECONE_INDEX")
    existing = [i.name for i in pc.list_indexes()]
    if index_name not in existing:
        pc.create_index(
            name=index_name,
            dimension=1536,  # for text-embedding-3-small
            metric="cosine",
            spec=ServerlessSpec(
                cloud=get_env("PINECONE_CLOUD"),
                region=get_env("PINECONE_REGION")
            ),
        )
    return pc.Index(index_name)
