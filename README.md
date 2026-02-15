# Research Paper Chatbot

Upload PDFs, extract text (LandingAI OCR with fallback for text PDFs), build local embeddings, store vectors in ChromaDB, and chat with a local Llama model grounded in retrieved context.

## Repo Structure

```
/
  backend/
  frontend/
  docker-compose.yml
  README.md
```

## Prerequisites

- Python 3.11+
- Node 18+
- Local Llama server (Ollama or llama.cpp)

## Step-by-step Setup (Local)

1) Create env file

```
cp env.example .env
```

2) Backend

```
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

3) Frontend

```
cd frontend
npm install
npm run dev
```

App runs at `http://localhost:5173`, backend at `http://localhost:8000`.

Note: the Vite dev server proxies `/api` to `http://127.0.0.1:8000` to avoid CORS.

## Step-by-step Setup (Docker)

```
docker-compose up --build
```

## Env Vars

- `LANDINGAI_API_KEY`, `LANDINGAI_ENDPOINT`, `LANDINGAI_MOCK`
- `EMBEDDING_MODEL`
- `LLM_MODE=AUTO|OLLAMA|LLAMACPP`
- `OLLAMA_BASE_URL`, `OLLAMA_MODEL`
- `LLAMA_CPP_BASE_URL`, `LLAMA_CPP_MODEL`, `LLAMA_CPP_OPENAI_COMPAT=true|false`
- `CHROMA_PERSIST_DIR`
- `LLM_TIMEOUT_SEC`
- `MAX_CONTEXT_CHARS`
- `LLM_MAX_TOKENS`

## Test All Scenarios

### 1) Health Check
- Visit `http://localhost:8000/api/health`
- Expect `{"status":"ok","mode":"OLLAMA|LLAMACPP|NONE"}`

### 2) Text-based PDF (PyMuPDF path)
- Use a PDF with selectable text
- Upload via UI
- Status should go `Processing -> Ready`
- Ask a question and verify citations show page ranges

### 3) OCR Path (LandingAI mock)
- Set `LANDINGAI_MOCK=true` in `.env`
- Upload a scanned PDF (no selectable text)
- Status should go `Processing -> Ready`
- Ask a question and verify answer cites mock content

### 4) OCR Path (LandingAI real)
- Set `LANDINGAI_MOCK=false`
- Set `LANDINGAI_API_KEY` and `LANDINGAI_ENDPOINT`
- Upload a scanned PDF
- Verify extracted text is grounded in OCR results

### 5) LLM Mode AUTO
- Ensure Ollama is running at `OLLAMA_BASE_URL`
- Ask a question, verify `mode` in `/api/health` is `OLLAMA`
- Stop Ollama, start llama.cpp at `LLAMA_CPP_BASE_URL`, verify `mode` is `LLAMACPP`

### 6) LLM Mode Forced
- Set `LLM_MODE=OLLAMA` and restart backend
- Stop Ollama -> `/api/chat` should error with friendly message
- Set `LLM_MODE=LLAMACPP` and repeat using llama.cpp

### 7) Nearby Passages
- Ask a question with `Nearby passages` toggle on
- Verify right panel shows related passages

### 8) Reindex
- Use `POST /api/papers/{paper_id}/reindex` (or re-upload)
- Verify status resets to `Processing` and returns to `Ready`

### 9) Unit Tests

```
cd backend
pytest
```

## Example Chat Questions

Use these in the UI or `/api/chat` to explore the uploaded PDF:

- "Summarize the key contributions."
- "What problem does the paper solve?"
- "List the main methods or components introduced."
- "What datasets or benchmarks are used?"
- "What are the core experimental results?"
- "Give me a 5-bullet summary with citations."

## Troubleshooting

- Ollama not running: start Ollama and ensure `OLLAMA_BASE_URL` is reachable.
- llama.cpp endpoint mismatch: toggle `LLAMA_CPP_OPENAI_COMPAT=true|false`.
- OCR credentials missing: set `LANDINGAI_MOCK=true` to use mock OCR.

## Performance Tips

- Reduce latency by lowering `MAX_CONTEXT_CHARS` and `LLM_MAX_TOKENS`.
- Increase Ollama speed by giving Docker more CPU/RAM.
- If Ollama runs in Docker, set:
  - `OLLAMA_NUM_THREAD`
  - `OLLAMA_NUM_GPU`
  - `OLLAMA_KEEP_ALIVE`

## UI Tabs

- **OCR**: Upload PDFs, run OCR/text extraction, and chat with grounded answers and citations.
- **Code Generator**: Ask for small math/utility code snippets and receive code-only output with a copy button.

## Concept Notes

- OCR concepts: `README_OCR_CONCEPTS.md`
- Code generator concepts: `README_CODE_CONCEPTS.md`

## Notes

- Default LLM settings target `http://localhost:11434` (Ollama) and `http://localhost:8080` (llama.cpp). Update `.env` to match your local setup.
