# Research Paper Chatbot — How It Works

This document explains the system architecture, data flow, and the APIs/services used in this project.

## High-Level Flow

1) **Upload PDF** → store file on disk and enqueue ingestion  
2) **Text extraction** → PyMuPDF for selectable text, else LandingAI OCR  
3) **Normalize + chunk** → clean text, chunk with overlap  
4) **Embed + store** → sentence-transformers embeddings + ChromaDB  
5) **Chat** → embed query, retrieve top‑k chunks, build prompt  
6) **LLM answer** → call local Ollama or llama.cpp  
7) **UI** → show answer, citations, nearby passages, suggestions

## Backend Services and Responsibilities

### 1) OCR and PDF Text Extraction
- **PyMuPDF (`fitz`)**: used when PDF has selectable text  
  - `backend/app/services/pdf_text.py`
- **LandingAI OCR**: used when PDF is scanned or text is not selectable  
  - `backend/app/services/ocr_landingai.py`
  - Supports `LANDINGAI_MOCK=true` to run without credentials

Purpose: convert PDF into page‑level text for downstream chunking and embeddings.

### 2) Text Normalization + Chunking
Files:
- `backend/app/utils/text.py`

Steps:
- Header/footer removal heuristic  
- Fix broken hyphenation and line breaks  
- Chunk into overlapping windows (default: 800 tokens, 120 overlap)  

Purpose: create semantically coherent chunks for retrieval.

### 3) Embeddings
File:
- `backend/app/services/embeddings.py`

Model:
- `sentence-transformers` (configurable via `EMBEDDING_MODEL`)

Purpose: convert chunks and queries into vectors for similarity search.

### 4) Vector Store (ChromaDB)
File:
- `backend/app/services/chroma_store.py`

Storage:
- Persistent local storage at `backend/data/chroma`

Purpose: store and query embeddings for retrieval.

### 5) LLM Adapter (Ollama / llama.cpp)
File:
- `backend/app/services/llm_client.py`

Modes:
- **AUTO** (default): prefer Ollama, fallback to llama.cpp  
- **OLLAMA**: `OLLAMA_URL` / `OLLAMA_BASE_URL`  
- **LLAMACPP**: `LLAMA_CPP_BASE_URL` (OpenAI‑compatible or /completion)

Purpose: generate grounded answers from retrieved context.

## Query Flow (What Happens on /api/chat)

1) **Frontend sends** `/api/chat` with `{paper_id, message, top_k, include_nearby}`  
2) **Embed the query** using sentence-transformers  
   - `backend/app/services/embeddings.py`  
3) **ChromaDB similarity search**  
   - `query_chunks()` on collection `papers`  
   - optional filter by `paper_id`  
4) **Build context + citations**  
   - each chunk includes `paper_id`, `filename`, `page_start`, `page_end`  
5) **Prompt the LLM**  
   - system: “Answer ONLY using provided context”  
   - user: “Context: … Question: …”  
6) **Return response**  
   - `answer`, `citations`, `nearby`, optional `retrieved`  
7) **UI renders** answer + citations + nearby passages

## Backend API Endpoints

### Papers
- `POST /api/papers/upload`  
  Upload PDF and start ingestion in background.

- `GET /api/papers`  
  List papers with status and errors.

- `GET /api/papers/{paper_id}`  
  Fetch one paper by ID.

- `POST /api/papers/{paper_id}/reindex`  
  Re-run extraction + embeddings + indexing.

- `GET /api/papers/{paper_id}/chunks`  
  Debug: return sample indexed chunks for a paper.

### Chat
- `POST /api/chat`  
  Request body:  
  ```
  { paper_id?: string|null, message: string, top_k: number, include_nearby: boolean, debug?: boolean }
  ```
  Response includes answer, citations, nearby passages, and optional retrieved chunks.

### Code Assistant
- `POST /api/code`
  Request body:
  ```
  { prompt: string, language: "python"|"javascript"|"typescript" }
  ```
  Returns code-only answer from the local LLM.

### Suggestions
- `GET /api/papers/{paper_id}/suggestions`  
  Returns keyword suggestions extracted from indexed chunks.

### Debug
- `GET /api/debug/chroma`  
  Show sample chunks from ChromaDB.
- `GET /api/debug/config`  
  Show active config + env source.

### Health
- `GET /api/health`  
  Returns LLM mode and status.

## Frontend UI

Files:
- `frontend/src/App.tsx`  
- `frontend/src/components/*`

Key UI features:
- Sidebar: upload + paper selection  
- Main panel: chat + controls  
- Right panel: citations + nearby passages  
- Suggestions: clickable chips based on document content
- Code Assistant tab: generate small code snippets (math/utility)

## External Services Used

1) **LandingAI OCR**  
   - Used only when text-based extraction fails.  
   - Optional mock mode for development.

2) **Local LLM** (Ollama or llama.cpp)  
   - Local inference for answers.

3) **Sentence‑Transformers**  
   - Local embeddings model (configurable).

4) **ChromaDB**  
   - Embedded vector DB (persistent).

---

If you want a sequence diagram or API call trace, I can add it.
