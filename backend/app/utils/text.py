from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, List, Optional

from app.services.ocr_landingai import PageText


@dataclass
class Chunk:
    chunk_id: str
    text: str
    page_start: Optional[int]
    page_end: Optional[int]
    section: Optional[str]


def normalize_pages(pages: List[PageText]) -> List[PageText]:
    if not pages:
        return pages

    top_lines = []
    bottom_lines = []
    for page in pages:
        lines = [ln.strip() for ln in page.text.splitlines() if ln.strip()]
        if lines:
            top_lines.append(lines[0])
            bottom_lines.append(lines[-1])

    def repeated_line(candidates: List[str]) -> Optional[str]:
        if not candidates:
            return None
        counts: dict[str, int] = {}
        for line in candidates:
            counts[line] = counts.get(line, 0) + 1
        most_common = max(counts.items(), key=lambda item: item[1])
        if most_common[1] >= max(2, int(len(pages) * 0.6)):
            return most_common[0]
        return None

    header = repeated_line(top_lines)
    footer = repeated_line(bottom_lines)

    cleaned_pages: List[PageText] = []
    for page in pages:
        text = page.text
        if header:
            text = text.replace(header, "", 1)
        if footer:
            text = text.replace(footer, "")
        text = _fix_hyphenation(text)
        text = _fix_line_breaks(text)
        cleaned_pages.append(PageText(page_number=page.page_number, text=text))
    return cleaned_pages


def _fix_hyphenation(text: str) -> str:
    return re.sub(r"(\w+)-\n(\w+)", r"\1\2", text)


def _fix_line_breaks(text: str) -> str:
    text = re.sub(r"\n{2,}", "\n\n", text)
    return re.sub(r"(?<!\n)\n(?!\n)", " ", text)


def detect_sections(pages: List[PageText]) -> dict[int, str]:
    section_by_page: dict[int, str] = {}
    pattern = re.compile(r"^(\d+(\.\d+)*\s+)?[A-Z][A-Za-z0-9\- ,]{3,}$")
    current = None
    for page in pages:
        lines = [ln.strip() for ln in page.text.splitlines() if ln.strip()]
        for line in lines[:6]:
            if pattern.match(line):
                current = line
                break
        if current:
            section_by_page[page.page_number] = current
    return section_by_page


def chunk_pages(
    pages: List[PageText],
    paper_id: str,
    chunk_tokens: int,
    overlap_tokens: int,
) -> List[Chunk]:
    if overlap_tokens >= chunk_tokens:
        raise ValueError("overlap_tokens must be smaller than chunk_tokens.")
    tokens: List[str] = []
    token_pages: List[int] = []
    for page in pages:
        for token in page.text.split():
            tokens.append(token)
            token_pages.append(page.page_number)

    sections_by_page = detect_sections(pages)

    chunks: List[Chunk] = []
    start = 0
    index = 0
    while start < len(tokens):
        end = min(len(tokens), start + chunk_tokens)
        chunk_tokens_list = tokens[start:end]
        page_slice = token_pages[start:end]
        page_start = min(page_slice) if page_slice else None
        page_end = max(page_slice) if page_slice else None
        section = None
        if page_start and page_start in sections_by_page:
            section = sections_by_page[page_start]
        chunk_text = " ".join(chunk_tokens_list)
        chunk_id = f"{paper_id}:{index}"
        chunks.append(
            Chunk(
                chunk_id=chunk_id,
                text=chunk_text,
                page_start=page_start,
                page_end=page_end,
                section=section,
            )
        )
        index += 1
        if end == len(tokens):
            break
        start = max(0, end - overlap_tokens)
    return chunks
