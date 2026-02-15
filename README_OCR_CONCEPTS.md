# OCR Concepts — Interview Notes

This document explains the OCR and document‑chat concepts used in this project, with concrete examples from the codebase.

## 1) OCR vs Text Extraction
**Concept:** PDFs may contain selectable text or only images (scanned pages).  
**Why it matters:** You must handle both for robust ingestion.

**Project example**
- Text‑based PDFs → `PyMuPDF` in `backend/app/services/pdf_text.py`
- Scanned PDFs → `LandingAI OCR` in `backend/app/services/ocr_landingai.py`
- Mock mode for development: `LANDINGAI_MOCK=true`

**Interview angle:** explain the decision tree and why OCR fallback avoids unnecessary cost while improving coverage.

---

## 2) Text Normalization
**Concept:** Raw OCR/text extraction is noisy.  
**Why it matters:** Noise hurts chunk quality and retrieval accuracy.

**Project example**
- Header/footer removal  
- Hyphenation fix (`word-\nwrap` → `wordwrap`)  
- Line‑break normalization  
Code: `backend/app/utils/text.py`

**Interview angle:** show how cleaning improves embeddings and retrieval stability.

---

## 3) Chunking + Overlap
**Concept:** Split long text into overlapping windows for precise retrieval.  
**Why it matters:** LLMs can’t handle full docs; embeddings need manageable pieces.

**Project example**
- Chunk size ~800 tokens, overlap ~120  
- Deterministic IDs: `{paper_id}:{chunk_index}`  
Code: `chunk_pages()` in `backend/app/utils/text.py`

**Interview angle:** discuss tradeoffs between chunk size, overlap, and recall/precision.

---

## 4) Embeddings
**Concept:** Convert text into vectors for semantic search.  
**Why it matters:** Retrieval depends on vector similarity.

**Project example**
- Sentence‑Transformers model (configurable via `EMBEDDING_MODEL`)  
Code: `backend/app/services/embeddings.py`

**Interview angle:** explain local embeddings for privacy, cost, and offline use.

---

## 5) Vector Database (ChromaDB)
**Concept:** Store and query embeddings with metadata filters.  
**Why it matters:** Enables efficient top‑k retrieval and citations.

**Project example**
- Persistent store in `backend/data/chroma`  
- Collection: `papers`  
Code: `backend/app/services/chroma_store.py`

**Interview angle:** show how metadata (paper_id, page ranges) enables scoped search.

---

## 6) Retrieval‑Augmented Generation (RAG)
**Concept:** Retrieve chunks and pass them as context to the LLM.  
**Why it matters:** Answers are grounded and traceable.

**Project example**
- `/api/chat` embeds query, queries Chroma, builds prompt  
Code: `backend/app/main.py`

**Interview angle:** explain how RAG reduces hallucinations.

---

## 7) Citations + Provenance
**Concept:** Each answer should cite its source.  
**Why it matters:** Users can verify answers.

**Project example**
- Metadata includes `page_start`/`page_end`  
Code: `backend/app/services/ingest.py`, `backend/app/main.py`

**Interview angle:** show how chunk metadata maps to page‑level citations.

---

## 8) Suggestions UI
**Concept:** Suggest terms from the document to guide queries.  
**Why it matters:** Helps users discover what to ask.

**Project example**
- `/api/papers/{paper_id}/suggestions`  
- Chips rendered above chat input  
Code: `backend/app/utils/text.py`, `frontend/src/components/ChatPanel.tsx`

**Interview angle:** explain how lightweight keyword extraction improves UX.

---

## 9) Debugging & Observability
**Concept:** Simple endpoints to inspect indexed data and config.  
**Why it matters:** Faster troubleshooting.

**Project example**
- `/api/debug/chroma`, `/api/debug/config`  
Code: `backend/app/main.py`

**Interview angle:** mention how debug endpoints speed diagnosis in RAG systems.
