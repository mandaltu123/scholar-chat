from __future__ import annotations

import logging
import time
import os
import uuid
from typing import List, Optional

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings, REPO_DIR
from app.models import (
    ChatRequest,
    ChatResponse,
    Citation,
    ChunksResponse,
    ChunkPreview,
    CodeRequest,
    CodeResponse,
    DebugChromaResponse,
    DebugConfigResponse,
    HealthResponse,
    NearbyItem,
    PaperInfo,
    UploadResponse,
    RetrievedItem,
    SuggestionsResponse,
    ProductItem,
    ProductListResponse,
    UploadProductsResponse,
)
from app.services.chroma_store import get_chunks_by_ids, query_chunks, get_chunks
from app.utils.text import extract_suggestions
from app.services.products import (
    upload_csv,
    list_products,
    search_products,
    also_bought,
    product_to_dict,
    upload_copurchases,
    build_product_neighbors,
    get_product_by_id,
    get_products_by_ids,
    also_bought_ml,
)
from app.db import init_db
from app.services.embeddings import embed_query
from app.services.ingest import ingest_paper
from app.services.llm_client import get_llm_client
from app.services.paper_store import PaperStore

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name)
    init_db()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
        allow_origin_regex=".*",
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        request_id = request.headers.get(settings.request_id_header, str(uuid.uuid4()))
        start = time.time()
        response = await call_next(request)
        duration_ms = int((time.time() - start) * 1000)
        response.headers[settings.request_id_header] = request_id
        logger.info(
            "request_id=%s method=%s path=%s status=%s duration_ms=%s",
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.exception("Unhandled error")
        return JSONResponse(
            status_code=500,
            content={"detail": "Unexpected server error."},
        )

    @app.get("/api/health", response_model=HealthResponse)
    async def health():
        client = get_llm_client()
        return HealthResponse(status="ok", mode=client.mode)

    @app.post("/api/papers/upload", response_model=UploadResponse)
    async def upload_paper(background: BackgroundTasks, file: UploadFile = File(...)):
        if file.content_type not in {"application/pdf"}:
            raise HTTPException(status_code=400, detail="Only PDF files supported.")
        settings = get_settings()
        max_bytes = settings.max_upload_mb * 1024 * 1024
        contents = await file.read()
        if len(contents) > max_bytes:
            raise HTTPException(status_code=400, detail="File too large.")

        paper_id = str(uuid.uuid4())
        paper_dir = os.path.join(settings.papers_dir, paper_id)
        os.makedirs(paper_dir, exist_ok=True)
        pdf_path = os.path.join(paper_dir, "original.pdf")
        with open(pdf_path, "wb") as fh:
            fh.write(contents)

        store = PaperStore()
        store.create(paper_id, file.filename, "Processing")
        background.add_task(ingest_paper, paper_id, file.filename, pdf_path)

        return UploadResponse(paper_id=paper_id, filename=file.filename, status="Processing")

    @app.get("/api/papers", response_model=List[PaperInfo])
    async def list_papers():
        store = PaperStore()
        return store.list_papers()

    @app.get("/api/papers/{paper_id}", response_model=PaperInfo)
    async def get_paper(paper_id: str):
        store = PaperStore()
        paper = store.get(paper_id)
        if not paper:
            raise HTTPException(status_code=404, detail="Paper not found.")
        return paper

    @app.post("/api/papers/{paper_id}/reindex", response_model=PaperInfo)
    async def reindex_paper(paper_id: str, background: BackgroundTasks):
        store = PaperStore()
        paper = store.get(paper_id)
        if not paper:
            raise HTTPException(status_code=404, detail="Paper not found.")
        pdf_path = os.path.join(settings.papers_dir, paper_id, "original.pdf")
        if not os.path.exists(pdf_path):
            raise HTTPException(status_code=404, detail="PDF file missing.")
        store.update(paper_id, "Processing", None)
        background.add_task(ingest_paper, paper_id, paper["filename"], pdf_path)
        return store.get(paper_id)

    @app.get("/api/papers/{paper_id}/chunks", response_model=ChunksResponse)
    async def list_chunks(paper_id: str, limit: int = 5, include_all: bool = False):
        where = {"paper_id": paper_id}
        data = get_chunks(where=where, limit=limit)
        ids = data.get("ids", [])
        if include_all and not ids:
            data = get_chunks(where=None, limit=limit)
            ids = data.get("ids", [])
        chunks = []
        for chunk_id, text, metadata in zip(
            ids,
            data.get("documents", []),
            data.get("metadatas", []),
        ):
            chunks.append(
                ChunkPreview(
                    chunk_id=chunk_id,
                    text=text or "",
                    metadata=metadata or {},
                )
            )
        return ChunksResponse(paper_id=paper_id, count=len(ids), chunks=chunks)

    @app.get("/api/debug/chroma", response_model=DebugChromaResponse)
    async def debug_chroma(limit: int = 5):
        data = get_chunks(where=None, limit=limit)
        ids = data.get("ids", [])
        chunks = []
        for chunk_id, text, metadata in zip(
            ids,
            data.get("documents", []),
            data.get("metadatas", []),
        ):
            chunks.append(
                ChunkPreview(
                    chunk_id=chunk_id,
                    text=text or "",
                    metadata=metadata or {},
                )
            )
        return DebugChromaResponse(count=len(ids), chunks=chunks)

    @app.get("/api/debug/config", response_model=DebugConfigResponse)
    async def debug_config():
        settings = get_settings()
        env_file = os.environ.get("ENV_FILE", str(REPO_DIR / ".env"))
        return DebugConfigResponse(
            chroma_persist_dir=settings.chroma_persist_dir,
            papers_dir=settings.papers_dir,
            ollama_base_url=settings.ollama_base_url,
            ollama_model=settings.ollama_model,
            llm_timeout_sec=settings.llm_timeout_sec,
            llm_retries=settings.llm_retries,
            env_file=env_file,
            env_file_exists=os.path.exists(env_file),
        )

    @app.post("/api/chat", response_model=ChatResponse)
    async def chat(request: ChatRequest):
        settings = get_settings()
        embedding = embed_query(request.message)
        where = {"paper_id": request.paper_id} if request.paper_id else None
        result = query_chunks(embedding, request.top_k or settings.default_top_k, where)

        ids = result.get("ids", [[]])[0]
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        citations: List[Citation] = []
        retrieved: List[RetrievedItem] = []
        for idx, chunk_id in enumerate(ids):
            metadata = metadatas[idx] or {}
            citations.append(
                Citation(
                    paper_id=metadata.get("paper_id", ""),
                    filename=metadata.get("filename", ""),
                    chunk_id=chunk_id,
                    page_start=metadata.get("page_start"),
                    page_end=metadata.get("page_end"),
                    section=metadata.get("section"),
                    score=float(distances[idx]) if idx < len(distances) else 0.0,
                )
            )
            retrieved.append(
                RetrievedItem(
                    chunk_id=chunk_id,
                    text=documents[idx],
                    score=float(distances[idx]) if idx < len(distances) else 0.0,
                    metadata=metadata,
                )
            )

        nearby: List[NearbyItem] = []
        if request.include_nearby and ids:
            best_id = ids[0]
            try:
                paper_id, idx = best_id.split(":")
                base_index = int(idx)
                neighbor_ids = []
                if base_index - 1 >= 0:
                    neighbor_ids.append(f"{paper_id}:{base_index - 1}")
                neighbor_ids.append(f"{paper_id}:{base_index + 1}")
                neighbor_data = get_chunks_by_ids(neighbor_ids)
                for doc, meta in zip(
                    neighbor_data.get("documents", []),
                    neighbor_data.get("metadatas", []),
                ):
                    if not meta:
                        continue
                    snippet = (doc or "")[:240]
                    nearby.append(
                        NearbyItem(
                            title=meta.get("filename", "Related passage"),
                            snippet=snippet,
                            chunk_id=meta.get("chunk_id", ""),
                            score=0.0,
                        )
                    )
            except Exception:
                logger.exception("Failed to build nearby passages.")

        if not ids:
            return ChatResponse(
                answer="I could not find the answer in the provided papers.",
                citations=[],
                nearby=[],
                retrieved=retrieved if request.debug else None,
            )

        system_prompt = (
            "You are a research assistant. Answer ONLY using the provided context. "
            "If the answer is not in the context, say you could not find it."
        )
        context_blocks = []
        for item in retrieved:
            meta = item.metadata
            cite = f"[{meta.get('filename')} p.{meta.get('page_start')}-{meta.get('page_end')}]"
            context_blocks.append(f"{cite}\n{item.text}")
        context = "\n\n".join(context_blocks)
        if len(context) > settings.max_context_chars:
            context = context[: settings.max_context_chars] + "\n\n[Truncated]"
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {request.message}"},
        ]
        client = get_llm_client()
        try:
            answer = client.chat(messages, max_tokens=settings.llm_max_tokens)
        except RuntimeError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

        response = ChatResponse(
            answer=answer,
            citations=citations,
            nearby=nearby,
            retrieved=retrieved if request.debug else None,
        )
        return response

    @app.get("/api/papers/{paper_id}/suggestions", response_model=SuggestionsResponse)
    async def suggestions(paper_id: str, limit: int = 6):
        data = get_chunks(where={"paper_id": paper_id}, limit=12)
        texts = [doc for doc in data.get("documents", []) if doc]
        suggestions = extract_suggestions(texts, limit=limit)
        return SuggestionsResponse(paper_id=paper_id, suggestions=suggestions)

    @app.post("/api/code", response_model=CodeResponse)
    async def generate_code(request: CodeRequest):
        system_prompt = (
            "You are a senior software engineer. Return only the code, no prose. "
            "Include brief inline comments where helpful."
        )
        messages = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": f"Language: {request.language}\nTask: {request.prompt}",
            },
        ]
        client = get_llm_client()
        try:
            answer = client.chat(messages, max_tokens=get_settings().llm_max_tokens)
        except RuntimeError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        return CodeResponse(answer=answer)

    @app.post("/api/products/upload-csv", response_model=UploadProductsResponse)
    async def upload_products(file: UploadFile = File(...)):
        if file.content_type not in {"text/csv", "application/vnd.ms-excel"}:
            raise HTTPException(status_code=400, detail="Only CSV files supported.")
        try:
            inserted, skipped, total, errors = upload_csv(file.file)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return UploadProductsResponse(
            inserted=inserted, skipped=skipped, total=total, errors_sample=errors
        )

    @app.post("/api/products/upload-copurchases", response_model=UploadProductsResponse)
    async def upload_copurchase_csv(file: UploadFile = File(...)):
        if file.content_type not in {"text/csv", "application/vnd.ms-excel"}:
            raise HTTPException(status_code=400, detail="Only CSV files supported.")
        try:
            inserted, skipped, total, errors, co_map = upload_copurchases(file.file)
            build_product_neighbors(co_map)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return UploadProductsResponse(
            inserted=inserted, skipped=skipped, total=total, errors_sample=errors
        )

    @app.get("/api/products", response_model=ProductListResponse)
    async def get_products(
        page: int = 1,
        page_size: int = 20,
        sort: str = "title",
        order: str = "asc",
    ):
        items, total = list_products(page, page_size, sort, order)
        total_pages = max(1, (total + page_size - 1) // page_size)
        return ProductListResponse(
            items=[ProductItem(**product_to_dict(item)) for item in items],
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        )

    @app.get("/api/products/search", response_model=ProductListResponse)
    async def search_products_endpoint(
        q: str,
        page: int = 1,
        page_size: int = 20,
    ):
        items, total = search_products(q, page, page_size)
        total_pages = max(1, (total + page_size - 1) // page_size)
        return ProductListResponse(
            items=[ProductItem(**product_to_dict(item)) for item in items],
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        )

    @app.get("/api/products/also-bought", response_model=List[ProductItem])
    async def also_bought_endpoint(product_id: Optional[str] = None, q: Optional[str] = None):
        if not product_id and not q:
            raise HTTPException(status_code=400, detail="product_id or q required")
        if product_id:
            product = get_product_by_id(product_id)
        else:
            search_items, _ = search_products(q or "", 1, 1)
            product = search_items[0] if search_items else None

        if product:
            neighbor_ids = also_bought_ml(product)
            if neighbor_ids:
                neighbors = get_products_by_ids(neighbor_ids)
                return [ProductItem(**product_to_dict(item)) for item in neighbors]
        return []

    return app


app = create_app()
