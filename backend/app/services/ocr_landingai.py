from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from typing import List, Optional

import requests

from app.config import get_settings


@dataclass
class PageText:
    page_number: int
    text: str
    blocks: Optional[list] = None


def _mock_page_text(pdf_path: str) -> List[PageText]:
    settings = get_settings()
    seed = hashlib.md5(pdf_path.encode("utf-8")).hexdigest()[:8]
    base = (
        "LandingAI mock OCR output. Replace LANDINGAI_MOCK=false "
        "and configure LANDINGAI_API_KEY for real OCR."
    )
    pages = []
    for idx in range(1, 4):
        pages.append(
            PageText(
                page_number=idx,
                text=f"{base}\nSeed: {seed}\nPage {idx} content for testing.",
            )
        )
    return pages


def extract_pdf_text(pdf_path: str) -> List[PageText]:
    settings = get_settings()
    if settings.landingai_mock:
        return _mock_page_text(pdf_path)

    if not settings.landingai_api_key or not settings.landingai_endpoint:
        raise RuntimeError(
            "LandingAI credentials missing. Set LANDINGAI_API_KEY and "
            "LANDINGAI_ENDPOINT, or enable LANDINGAI_MOCK=true."
        )

    headers = {"Authorization": f"Bearer {settings.landingai_api_key}"}
    with open(pdf_path, "rb") as fh:
        files = {"file": fh}
        response = requests.post(
            settings.landingai_endpoint,
            headers=headers,
            files=files,
            timeout=120,
        )
    if response.status_code >= 400:
        raise RuntimeError(
            f"LandingAI OCR failed: {response.status_code} {response.text}"
        )

    data = response.json()
    pages = []
    for page in data.get("pages", []):
        pages.append(
            PageText(
                page_number=int(page.get("page_number", len(pages) + 1)),
                text=page.get("text", ""),
                blocks=page.get("blocks", []),
            )
        )
    return pages
