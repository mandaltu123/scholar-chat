# ScholarChat — Agentic Research Paper Chatbot

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-green?logo=fastapi&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o--mini-412991?logo=openai&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_Store-orange)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-async-336791?logo=postgresql&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

**Upload academic PDFs and have a multi-turn conversation with them.** Supports both digital and scanned PDFs via OCR, stores paper metadata in PostgreSQL, embeddings in ChromaDB, and serves a clean REST API for frontend integration.

## What It Does

- Upload research papers (PDF) — digital or scanned
- Extracts text via pypdf or LandingAI OCR (for scanned documents)
- Chunks, embeds, and stores in ChromaDB per document
- Answers questions with context retrieved from the correct paper
- Maintains paper registry in PostgreSQL (metadata, ingestion status)
- Multi-turn: maintains conversation context per session
- Includes product catalog mode (query products like a knowledge base)

## Architecture

```
PDF Upload
    │
    ├── digital ──► pypdf text extraction
    └── scanned ──► LandingAI OCR
                          │
                          ▼
                  Text chunking + cleaning
                          │
                          ▼
                  OpenAI embeddings → ChromaDB
                          │
                          ▼
                  PostgreSQL (paper metadata)

User query
    │
    ▼
ChromaDB similarity search (per doc_id)
    │
    ▼
OpenAI GPT answer generation
    │
    ▼
REST API response
```

## Quick Start

```bash
cd ScholarRAG-Agentic-Research-Paper-Chatbot/backend
pip install -r requirements.txt
cp .env.example .env

# Start ChromaDB
docker run -p 8001:8000 chromadb/chroma

# Run migrations and start API
uvicorn app.main:app --reload
# Docs at http://localhost:8000/docs
```

## API Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/papers/upload` | Upload and ingest a PDF |
| POST | `/papers/{id}/chat` | Ask a question about a paper |
| GET | `/papers` | List all ingested papers |
| POST | `/products/search` | Query product knowledge base |

## Tech Stack

- **Embedding + Generation**: OpenAI (`text-embedding-3-small`, `gpt-4o-mini`)
- **OCR**: LandingAI (scanned PDFs)
- **Vector Store**: ChromaDB
- **Database**: PostgreSQL (SQLAlchemy async)
- **API**: FastAPI + Uvicorn
- **Containerization**: Docker Compose

## Project Structure

```
ScholarRAG-Agentic-Research-Paper-Chatbot/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── models.py          # SQLAlchemy models
│   │   ├── db.py              # Database session
│   │   ├── services/
│   │   │   ├── ingest.py      # PDF ingestion pipeline
│   │   │   ├── pdf_text.py    # Text extraction
│   │   │   ├── ocr_landingai.py  # Scanned PDF OCR
│   │   │   ├── chroma_store.py   # ChromaDB operations
│   │   │   ├── embeddings.py     # OpenAI embeddings
│   │   │   ├── llm_client.py     # Chat generation
│   │   │   └── paper_store.py    # Paper metadata CRUD
│   │   └── core/config.py
│   ├── tests/
│   └── requirements.txt
├── docker-compose.yml
└── README.md
```

## License

MIT — see [LICENSE](LICENSE)
