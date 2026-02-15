# Research Paper Chatbot — Concepts for Interviews

This document explains the core concepts used in the project with concrete examples from the codebase.

## 1) OCR vs Text Extraction
**Concept:** PDFs may contain selectable text or only images (scanned pages).  
**Why it matters:** You must handle both for robust ingestion.

**Project example**
- Text-based PDFs → `PyMuPDF` in `backend/app/services/pdf_text.py`
- Scanned PDFs → `LandingAI OCR` in `backend/app/services/ocr_landingai.py`
- Mock mode for development: `LANDINGAI_MOCK=true`

**Interview angle:** how you detect text availability and fall back to OCR.

---

## 2) Text Normalization
**Concept:** Raw OCR/text extraction is noisy.  
**Why it matters:** Noise hurts chunk quality and retrieval accuracy.

**Project example**
- Header/footer removal heuristic  
- Hyphenation fix (`word-\nwrap` → `wordwrap`)  
- Line break normalization  
Code: `backend/app/utils/text.py`

**Interview angle:** how you handle noisy OCR and real-world PDFs.

---

## 3) Chunking + Overlap
**Concept:** Split long text into overlapping windows so retrieval is precise.  
**Why it matters:** LLMs can’t handle full docs, and embeddings need manageable pieces.

**Project example**
- Chunk size ~800 tokens, overlap ~120  
- Deterministic IDs: `{paper_id}:{chunk_index}`  
Code: `chunk_pages()` in `backend/app/utils/text.py`

**Interview angle:** tradeoffs between chunk size, overlap, and retrieval quality.

---

## 4) Embeddings
**Concept:** Convert text into vectors for similarity search.  
**Why it matters:** Retrieval (RAG) depends on semantic similarity.

**Project example**
- Sentence‑Transformers model (configurable via `EMBEDDING_MODEL`)  
Code: `backend/app/services/embeddings.py`

**Interview angle:** why local embeddings vs API embeddings, and model selection.

---

## 5) Vector Databases (ChromaDB)
**Concept:** Store and query embeddings with metadata filters.  
**Why it matters:** Enables efficient top‑k retrieval with metadata like page ranges.

**Project example**
- Persistent client at `backend/data/chroma`  
- Collection: `papers`  
Code: `backend/app/services/chroma_store.py`

**Interview angle:** embedding storage, metadata filters, and persistence.

---

## 6) Retrieval‑Augmented Generation (RAG)
**Concept:** Retrieve relevant chunks and pass them to the LLM as context.  
**Why it matters:** LLM answers are grounded and cite sources.

**Project example**
- `POST /api/chat` embeds query, queries Chroma top‑k  
- Builds prompt with citations  
Code: `backend/app/main.py`

**Interview angle:** explain why RAG reduces hallucination.

---

## 7) LLM Routing & Adapters
**Concept:** Abstract LLM providers behind a unified interface.  
**Why it matters:** Enables switching between Ollama and llama.cpp without changing app logic.

**Project example**
- AUTO mode: try Ollama, fallback to llama.cpp  
- Ollama `/api/chat`  
- llama.cpp OpenAI‑compatible `/v1/chat/completions` or `/completion`  
Code: `backend/app/services/llm_client.py`

**Interview angle:** resilience, provider abstractions, and health checks.

---

## 8) Prompt Construction
**Concept:** System prompts control behavior and restrict answers to context.  
**Why it matters:** Ensures grounded, safe responses.

**Project example**
- System message: “Answer ONLY using provided context.”  
Code: `backend/app/main.py`

**Interview angle:** prompt hygiene and context management.

---

## 9) Citations and Provenance
**Concept:** Each answer should cite the source chunk/page.  
**Why it matters:** Users need traceability and trust.

**Project example**
- Metadata includes `paper_id`, `filename`, `page_start`, `page_end`  
Code: `backend/app/services/ingest.py`, `backend/app/main.py`

**Interview angle:** explain how to map chunks → pages → citations.

---

## 10) Performance Tuning
**Concept:** Reduce latency by controlling prompt size and output length.  
**Why it matters:** Local LLMs can be slow with large context.

**Project example**
- `MAX_CONTEXT_CHARS` to truncate context  
- `LLM_MAX_TOKENS` to cap output length  
Code: `backend/app/main.py`, `backend/app/config.py`

**Interview angle:** balancing latency vs answer completeness.

---

## 11) Debugging & Observability
**Concept:** Provide simple endpoints to inspect indexed data and configuration.  
**Why it matters:** Faster iteration and troubleshooting.

**Project example**
- `/api/debug/chroma` shows sample chunks  
- `/api/debug/config` shows active settings  
Code: `backend/app/main.py`

**Interview angle:** building developer‑friendly diagnostics.

---

## 12) Frontend UX for RAG
**Concept:** UX should expose citations and related passages.  
**Why it matters:** Trust and exploration in research workflows.

**Project example**
- Right panel: citations + nearby passages  
- Suggestions chips based on document content  
Files: `frontend/src/components/*`

**Interview angle:** explain how UI supports interpretability.

---

If you want, I can add a “system design interview walkthrough” section with diagrams and tradeoffs.
