from app.utils.text import chunk_pages
from app.services.ocr_landingai import PageText


def test_chunk_overlap():
    tokens = [f"t{i}" for i in range(100)]
    text = " ".join(tokens)
    pages = [PageText(page_number=1, text=text)]

    chunks = chunk_pages(
        pages=pages, paper_id="paper", chunk_tokens=40, overlap_tokens=10
    )
    assert len(chunks) >= 3

    first_tokens = chunks[0].text.split()
    second_tokens = chunks[1].text.split()

    assert first_tokens[-10:] == second_tokens[:10]
