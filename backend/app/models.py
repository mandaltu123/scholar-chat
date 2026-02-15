from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


class PaperStatus(str):
    Processing = "Processing"
    Ready = "Ready"
    Error = "Error"


class PaperInfo(BaseModel):
    paper_id: str
    filename: str
    status: str
    error: Optional[str] = None


class UploadResponse(BaseModel):
    paper_id: str
    filename: str
    status: str


class ChatRequest(BaseModel):
    paper_id: Optional[str] = Field(None, description="Limit to a paper id")
    message: str
    top_k: int = Field(8, ge=1, le=20)
    include_nearby: bool = True
    debug: Optional[bool] = False


class Citation(BaseModel):
    paper_id: str
    filename: str
    chunk_id: str
    score: float
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    section: Optional[str] = None


class NearbyItem(BaseModel):
    title: str
    snippet: str
    chunk_id: str
    score: float


class RetrievedItem(BaseModel):
    chunk_id: str
    text: str
    score: float
    metadata: dict


class ChatResponse(BaseModel):
    answer: str
    citations: List[Citation]
    nearby: List[NearbyItem]
    retrieved: Optional[List[RetrievedItem]] = None


class HealthResponse(BaseModel):
    status: str
    mode: str


class ChunkPreview(BaseModel):
    chunk_id: str
    text: str
    metadata: dict


class ChunksResponse(BaseModel):
    paper_id: str
    count: int
    chunks: List[ChunkPreview]  


class DebugChromaResponse(BaseModel):
    count: int
    chunks: List[ChunkPreview]


class DebugConfigResponse(BaseModel):
    chroma_persist_dir: str
    papers_dir: str
    ollama_base_url: str
    ollama_model: str
    llm_timeout_sec: int
    llm_retries: int
    env_file: str
    env_file_exists: bool


class SuggestionsResponse(BaseModel):
    paper_id: str
    suggestions: List[str]


class CodeRequest(BaseModel):
    prompt: str
    language: str = "python"


class CodeResponse(BaseModel):
    answer: str


class ProductItem(BaseModel):
    product_id: str
    title: str
    category: str
    brand: Optional[str] = None
    price: Optional[float] = None
    rating: Optional[float] = None
    image_url: Optional[str] = None
    keywords: Optional[str] = None


class ProductListResponse(BaseModel):
    items: List[ProductItem]
    page: int
    page_size: int
    total: int
    total_pages: int


class UploadProductsResponse(BaseModel):
    inserted: int
    skipped: int
    total: int
    errors_sample: List[dict]
