# Backend — InstaLily Case Study

This backend powers the **InstaLily AI chat assistant**, handling:

- Intent classification (`install`, `product_info`, `compatibility`, `troubleshooting`)
- Fetching data from **PostgreSQL (RDS)**
- Retrieval-Augmented Generation (**RAG**) using **Pinecone**
- Returning structured, safe responses to the frontend


## Tech Stack

| Layer | Technology |
|--------|-------------|
| Framework | **FastAPI** |
| Language | **Python 3.9+** |
| Database | **PostgreSQL (AWS RDS)** |
| Vector DB | **Pinecone** |
| Embeddings | OpenAI / DeepSeek (configurable) |
| LLM API | OpenRouter (DeepSeek) or OpenAI |
| Hosting | Local / AWS EC2 / Render |

## Prerequisites

You’ll need:

1. **Python 3.9+**  
2. **PostgreSQL** (AWS RDS or local)  
3. **Pinecone account**  
4. **OpenRouter or OpenAI API key**


## Step 1 — Clone and Setup Environment

```bash
git clone https://github.com/<your-username>/instalily-case-study.git
cd instalily-case-study/backend
python3 -m venv BEvenv
source BEvenv/bin/activate
pip install -U pip wheel
pip install -r requirements.txt
```

## Step 2 - Data Preparation (Scraping & JSONL Files)

Before running the backend, ensure you’ve scraped and prepared the product data.

### Source

    All data comes from **PartSelect product pages** and **PartSelect blog articles**, scraped using the scripts inside:

    backend/scrapers/
    ├─ blog_scraper.py
    ├─ repair_scraper.py
    |─ parts_scraper_1.py
    |- parts_scraper_2.py
    └─ enrich_products_3.py

    We run these in order of above.

    These then make three JSONL files which we use as base data stores

    1. data/blog_data/filtered_articles.jsonl  (all blogs)
    2. data/repair_data/repairs.jsonl (all symptoms and fixes)
    3. parts1/enriched/product_details_with_main_image.jsonl (product details enriched with image and crossreferences)

    These will later be pushed into RDS and Pinecone

## Step 3 - Setup RDS and Pinecone

Choose PostgreSQL
Enable public access
Create the database

Sign up at https://app.pinecone.io

Create an index (example name: instalily-parts)

    Dimension: 1536 (for text-embedding-3-small)

    Metric: cosine

    Pod type: p1.x1 (free tier)

Note your API key and Environment region

## Step 4 - Environment Variables

Create a .env file in the root directory with the following variables:
```
OPENAI_API_KEY=your_openai_api_key
DEEPSEEK_API_KEY=your_deepseek_api_key
PINECONE_API_KEY
PINECONE_CLOUD
PINECONE_REGION
PINECONE_INDEX
```

## Step 5 - Optional RAG Setup Section
If you have product/blog data scraped into JSONL files, you can embed and index it in Pinecone:

```
python app/rag/chunker.py data/parts.jsonl --out RAG/chunks/chunks.jsonl
python app/rag/indexer.py --index instalily-parts --file RAG/chunks/chunks.jsonl
```

## Step 4 - Run the FastAPI Server

```uvicorn app.main:app --reload --port 5001 --log-level debug```

Test its health:
    curl http://localhost:5001/health

    You should see { "ok": true }

