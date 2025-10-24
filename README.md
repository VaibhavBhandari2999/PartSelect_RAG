# InstaLily — PartSelect Case Study

An end-to-end **AI Chat Assistant** for appliance parts: **scrape → store → search → answer**.

---

## Overview

This project builds a conversational system that helps users find, understand, and install appliance parts using **real product data** + **retrieval-augmented generation (RAG)**.

- **Frontend:** React chat UI that displays part details, prices, and images.
- **Backend:** FastAPI service that:
  - Classifies intent (`install`, `product_info`, `compatibility`, `other`)
  - Fetches data from **Postgres (RDS)**
  - Runs **RAG** (Pinecone + embeddings)
  - Returns structured JSON responses
- **Data:** Collected with Selenium scrapers from PartSelect’s product and blog pages.

---

## System Flow

1. **User message** → sent to backend with `session_id`
2. **Intent classification** (LLM)
3. **RDS Query**  
   - `product_info` / `compatibility` → query Postgres  
   - `install` / `how to` → run RAG over Pinecone
4. **Compose response** as JSON
5. **Frontend** displays either text or product fields with image

## 🧠 Tech Stack

| Layer         | Technologies                          |
|---------------|---------------------------------------|
| **Frontend**  | React + Vite + CSS                    |
| **Backend**   | FastAPI, Python 3.9+                  |
| **Database**  | PostgreSQL (RDS)                      |
| **Vector DB** | Pinecone                              |
| **LLMs**      | OpenAI / DeepSeek (via OpenRouter)    |
| **Scraping**  | Selenium (Chrome)                     |


## Quick Start

### Backend
See [`backend/README.md`](./backend/README.md)

### Frontend
See [`frontend/README.md`](./frontend/README.md)


Step 2 — Setup PostgreSQL (RDS)
Option A: AWS RDS

Go to AWS RDS Console

Create a PostgreSQL instance

Allow public access (for local testing)

Note your endpoint — looks like: