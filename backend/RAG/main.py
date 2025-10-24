import sys
from chunker import main as chunk_main
from indexer import main as index_main
# from retriever import query_pinecone

HELP = """
Usage:
  python main.py chunk        # chunk repairs + articles
  python main.py index        # embed + upload to Pinecone
  python main.py query "your question" [appliance]
"""

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(HELP); sys.exit(0)

    cmd = sys.argv[1].lower()
    if cmd == "chunk":
        chunk_main()
    elif cmd == "index":
        index_main()
    elif cmd == "query":
        q = sys.argv[2]
        app = sys.argv[3] if len(sys.argv) > 3 else None
        # query_pinecone(q, appliance=app)
    else:
        print(HELP)
