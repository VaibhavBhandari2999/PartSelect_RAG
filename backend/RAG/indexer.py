# indexer.py
import json
from tqdm import tqdm
from utils import get_pinecone_index
from embedder import embed_batch

import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--wipe", action="store_true", help="Delete all vectors before indexing")
args, _ = parser.parse_known_args()

def upsert_jsonl(jsonl_path: str, batch_size=64):
    index = get_pinecone_index()
    ids, texts, metas = [], [], []
    total = 0

    def flush():
        nonlocal ids, texts, metas, total
        if not ids:
            return
        embeddings = embed_batch(texts)
        vectors = [(ids[i], embeddings[i], metas[i]) for i in range(len(ids))]
        index.upsert(vectors=vectors)
        total += len(ids)
        ids.clear(); texts.clear(); metas.clear()

    with open(jsonl_path, "r", encoding="utf-8") as f:
        for line in tqdm(f, desc="upserting"):
            rec = json.loads(line)
            rid = rec.get("id")
            txt = rec.get("text")
            if not rid or not isinstance(txt, str) or not txt.strip():
                continue
            ids.append(rid)
            texts.append(txt)
            # metas.append({k: v for k, v in rec.items() if k != "text"})
            metas.append(rec)
            if len(ids) >= batch_size:
                flush()
    flush()
    print(f"Upserted {total} vectors to Pinecone index.")

def main():
    upsert_jsonl("./RAG/chunks/chunks.jsonl")

if __name__ == "__main__":
    main()
