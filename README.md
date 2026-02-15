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
- `PRODUCTS_DB_URL`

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

## Product Search

### Expected CSV Format
Required columns:
- `product_id`, `title`, `category`

Optional columns:
- `brand`, `price`, `rating`, `image_url`, `keywords` (comma‑separated)

The backend will infer common alternate names (e.g., `name` → `title`, `sku` → `product_id`).

### Sample CSV

```
product_id,title,category,brand,price,rating,keywords
1,Keyboard Pro,Electronics > Accessories,KeyCorp,49.99,4.6,"keyboard,mechanical"
2,Wireless Mouse,Electronics > Accessories,MouseCo,19.99,4.4,"mouse,wireless"
3,Laptop Bag,Bags > Laptop,CarryCo,29.99,4.5,"laptop,bag"
```

Sample dataset (1000 rows) is available at:
`testfiles/products_sample_1000.csv`

Sample co-purchase dataset (5000 rows) is available at:
`testfiles/copurchases_sample_5000.csv`

### API Examples

Upload:
```
curl -s -X POST http://127.0.0.1:8000/api/products/upload-csv \
  -F "file=@products.csv"
```

List:
```
curl -s "http://127.0.0.1:8000/api/products?page=1&page_size=20"
```

Search:
```
curl -s "http://127.0.0.1:8000/api/products/search?q=keyboard&page=1&page_size=20"
```

Also bought:
```
curl -s "http://127.0.0.1:8000/api/products/also-bought?q=keyboard"
```

Co-purchase upload (ML index):
```
curl -s -X POST http://127.0.0.1:8000/api/products/upload-copurchases \
  -F "file=@copurchases.csv"
```

Sample co-purchase CSV:
```
product_id,co_product_id,count
P0001,P0002,3
P0001,P0010,1
```

#### How co‑purchase data is created in real systems

- **Orders/transactions**: each order/session yields co‑purchase pairs among items in the same cart.
- **Aggregation**: counts are accumulated across all orders (e.g., `product_id`, `co_product_id`, `count`).
- **Offline jobs**: a daily/weekly batch job builds the co‑purchase CSV or directly updates a feature store/vector index.

### Concepts (How It Works)

- **Storage**: Products are stored in **MySQL** (not ChromaDB). We use indexed columns for fast lookups and pagination.
- **Search**: `/api/products/search` runs case‑insensitive contains queries on `title`, `keywords`, `brand`, and `category`, with a lightweight ranking (title > keywords > brand/category).
- **Pagination**: Server‑side pagination with `page` and `page_size` so the UI never loads the full catalog.
- **Also Bought (ML)**: `/api/products/also-bought` uses co‑purchase embeddings stored in Chroma (`product_neighbors`) to return nearest‑neighbor products. If no ML neighbors exist, it returns an empty list.

### MySQL Setup Notes

This project is configured for MySQL by default. Set this in your `.env`:

```
PRODUCTS_DB_URL=mysql+pymysql://root:Root%40123@127.0.0.1:3306/products_db
```

Important: the `@` in the password must be URL‑encoded as `%40`.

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
- Product search concepts: `README_PRODUCT_CONCEPTS.md`

## Notes

- Default LLM settings target `http://localhost:11434` (Ollama) and `http://localhost:8080` (llama.cpp). Update `.env` to match your local setup.
