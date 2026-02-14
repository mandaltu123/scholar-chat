from __future__ import annotations

import logging
import os
from typing import List

from app.config import get_settings
from app.services.ocr_landingai import extract_pdf_text
from app.services.pdf_text import has_selectable_text, extract_pdf_text_pymupdf
from app.services.embeddings import embed_texts
from app.services.chroma_store import upsert_chunks
from app.services.paper_store import PaperStore
from app.utils.text import normalize_pages, chunk_pages

logger = logging.getLogger(__name__)


def ingest_paper(paper_id: str, filename: str, pdf_path: str) -> None:
    settings = get_settings()
    store = PaperStore()
    try:
        if has_selectable_text(pdf_path):
            pages = extract_pdf_text_pymupdf(pdf_path)
        else:
            pages = extract_pdf_text(pdf_path)

        pages = normalize_pages(pages)
        chunks = chunk_pages(
            pages,
            paper_id=paper_id,
            chunk_tokens=settings.chunk_tokens,
            overlap_tokens=settings.overlap_tokens,
        )
        if not chunks:
            raise RuntimeError("No chunks produced from PDF text.")

        embeddings = embed_texts([chunk.text for chunk in chunks])
        metadatas = []
        for chunk in chunks:
            metadata = {
                "paper_id": paper_id,
                "filename": filename,
                "chunk_id": chunk.chunk_id,
                "page_start": chunk.page_start,
                "page_end": chunk.page_end,
                "section": chunk.section,
            }
            # Chroma metadata does not accept None values.
            metadatas.append({k: v for k, v in metadata.items() if v is not None})
        upsert_chunks(
            ids=[chunk.chunk_id for chunk in chunks],
            documents=[chunk.text for chunk in chunks],
            embeddings=embeddings,
            metadatas=metadatas,
        )
        logger.info(
            "Ingested %s chunks for %s into %s",
            len(chunks),
            paper_id,
            settings.chroma_persist_dir,
        )
        store.update(paper_id, "Ready", None)
    except Exception as exc:
        logger.exception("Ingestion failed for %s", paper_id)
        store.update(paper_id, "Error", str(exc))
