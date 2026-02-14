from __future__ import annotations

from typing import List
import fitz

from app.services.ocr_landingai import PageText


def has_selectable_text(pdf_path: str) -> bool:
    with fitz.open(pdf_path) as doc:
        for page in doc:
            text = page.get_text("text")
            if text and text.strip():
                return True
    return False


def extract_pdf_text_pymupdf(pdf_path: str) -> List[PageText]:
    pages: List[PageText] = []
    with fitz.open(pdf_path) as doc:
        for idx, page in enumerate(doc, start=1):
            text = page.get_text("text")
            pages.append(PageText(page_number=idx, text=text))
    return pages
