from __future__ import annotations

from functools import lru_cache
from typing import List, Optional, Dict

import chromadb
from chromadb.config import Settings as ChromaSettings
from pydantic import BaseModel

from app.config import get_settings


@lru_cache
def get_chroma_collection():
    if not hasattr(BaseModel, "model_fields"):
        BaseModel.model_fields = property(lambda self: self.__fields__)
    settings = get_settings()
    client = chromadb.PersistentClient(
        path=settings.chroma_persist_dir,
        settings=ChromaSettings(anonymized_telemetry=False),
    )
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


def get_chunks(where: Optional[Dict] = None, limit: int = 10):
    collection = get_chroma_collection()
    return collection.get(where=where, limit=limit, include=["documents", "metadatas"])


def count_chunks(where: Optional[Dict] = None) -> int:
    collection = get_chroma_collection()
    return collection.count(where=where)
