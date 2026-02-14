from __future__ import annotations

from functools import lru_cache
from typing import List, Optional, Dict

import chromadb

from app.config import get_settings


@lru_cache
def get_chroma_collection():
    settings = get_settings()
    client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
    return client.get_or_create_collection("papers")


def upsert_chunks(
    ids: List[str], documents: List[str], embeddings: List[List[float]], metadatas: List[dict]
) -> None:
    collection = get_chroma_collection()
    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
    )


def query_chunks(
    embedding: List[float],
    top_k: int,
    where: Optional[Dict] = None,
):
    collection = get_chroma_collection()
    return collection.query(
        query_embeddings=[embedding],
        n_results=top_k,
        where=where,
        include=["documents", "metadatas", "distances"],
    )


def get_chunks_by_ids(ids: List[str]):
    collection = get_chroma_collection()
    return collection.get(ids=ids, include=["documents", "metadatas"])
