# embedder.py
from utils import get_embed_client, get_env
import time

eclient = get_embed_client()
EMBED_MODEL = get_env("EMBED_MODEL", "text-embedding-3-small")

def embed_batch(texts, retries=5):
    # texts must be a list[str]
    if not isinstance(texts, list) or not all(isinstance(t, str) for t in texts):
        raise TypeError("embed_batch expects List[str]")
    for attempt in range(retries):
        try:
            res = eclient.embeddings.create(model=EMBED_MODEL, input=texts)
            return [d.embedding for d in res.data]
        except Exception as e:
            if attempt == retries - 1:
                raise
            time.sleep(1.5 * (attempt + 1))
