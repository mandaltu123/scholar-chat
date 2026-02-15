from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple

from sqlalchemy import asc, desc, func, or_, select, case
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy import Column, Float, String, Integer, Index

from app.db import Base, SessionLocal
from app.services.embeddings import embed_texts
from app.services.chroma_store import upsert_product_embeddings, query_product_neighbors


class Product(Base):
    __tablename__ = "products"

    product_id = Column(String(64), primary_key=True, index=True)
    title = Column(String(512), nullable=False, index=True)
    category = Column(String(255), nullable=False, index=True)
    brand = Column(String(255), nullable=True, index=True)
    price = Column(Float, nullable=True)
    rating = Column(Float, nullable=True)
    image_url = Column(String(1024), nullable=True)
    keywords = Column(String(1024), nullable=True)


Index("idx_products_title", Product.title)
Index("idx_products_category", Product.category)
Index("idx_products_brand", Product.brand)


CANONICAL_FIELDS = {
    "product_id": ["product_id", "id", "sku", "asin"],
    "title": ["title", "name", "product_name"],
    "category": ["category", "categories", "dept"],
    "brand": ["brand", "manufacturer", "maker"],
    "price": ["price", "cost", "amount"],
    "rating": ["rating", "stars", "score"],
    "image_url": ["image_url", "image", "imageurl", "image_link"],
    "keywords": ["keywords", "tags", "tag", "key_words"],
}


def _normalize_header(value: str) -> str:
    return value.strip().lower().replace(" ", "_")


def infer_mapping(headers: Iterable[str]) -> Dict[str, str]:
    normalized = {header: _normalize_header(header) for header in headers}
    mapping: Dict[str, str] = {}
    for canonical, aliases in CANONICAL_FIELDS.items():
        for header, norm in normalized.items():
            if norm in aliases:
                mapping[canonical] = header
                break
    return mapping


def _parse_float(value: str) -> Optional[float]:
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _csv_text_reader(file_obj):
    if isinstance(file_obj, io.TextIOBase):
        return file_obj
    try:
        file_obj.seek(0)
    except Exception:
        pass
    try:
        buffer = io.BufferedReader(file_obj)
        return io.TextIOWrapper(buffer, encoding="utf-8", newline="")
    except Exception:
        raw = file_obj.read()
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8", errors="ignore")
        return io.StringIO(raw)


def upload_csv(file_obj, errors_limit: int = 5) -> Tuple[int, int, int, List[dict]]:
    wrapper = _csv_text_reader(file_obj)
    reader = csv.DictReader(wrapper)
    if reader.fieldnames is None:
        raise ValueError("CSV file is missing headers.")

    mapping = infer_mapping(reader.fieldnames)
    required = ["product_id", "title", "category"]
    for field in required:
        if field not in mapping:
            raise ValueError(f"Missing required column: {field}")

    inserted = 0
    skipped = 0
    total = 0
    errors: List[dict] = []

    batch: List[dict] = []
    for row in reader:
        total += 1
        product_id = (row.get(mapping["product_id"]) or "").strip()
        title = (row.get(mapping["title"]) or "").strip()
        category = (row.get(mapping["category"]) or "").strip()
        if not product_id or not title or not category:
            skipped += 1
            if len(errors) < errors_limit:
                errors.append(
                    {"row": total, "error": "Missing product_id/title/category"}
                )
            continue

        price = _parse_float(row.get(mapping.get("price", "")) or "")
        rating = _parse_float(row.get(mapping.get("rating", "")) or "")
        product = {
            "product_id": product_id,
            "title": title,
            "category": category,
            "brand": (row.get(mapping.get("brand", "")) or "").strip() or None,
            "price": price,
            "rating": rating,
            "image_url": (row.get(mapping.get("image_url", "")) or "").strip()
            or None,
            "keywords": (row.get(mapping.get("keywords", "")) or "").strip()
            or None,
        }
        batch.append(product)

        if len(batch) >= 500:
            inserted += _flush_batch(batch, errors, errors_limit)
            batch = []

    if batch:
        inserted += _flush_batch(batch, errors, errors_limit)

    skipped = total - inserted
    return inserted, skipped, total, errors


def _flush_batch(batch: List[dict], errors: List[dict], errors_limit: int) -> int:
    session: Session = SessionLocal()
    inserted = 0
    try:
        session.bulk_insert_mappings(Product, batch)
        session.commit()
        inserted = len(batch)
    except IntegrityError as exc:
        session.rollback()
        for row in batch:
            try:
                session.add(Product(**row))
                session.commit()
                inserted += 1
            except IntegrityError:
                session.rollback()
                if len(errors) < errors_limit:
                    errors.append({"row": row.get("product_id"), "error": "Duplicate"})
    finally:
        session.close()
    return inserted


def upload_copurchases(file_obj, errors_limit: int = 5) -> Tuple[int, int, int, List[dict], Dict[str, Dict[str, int]]]:
    wrapper = _csv_text_reader(file_obj)
    reader = csv.DictReader(wrapper)
    if reader.fieldnames is None:
        raise ValueError("CSV file is missing headers.")

    headers = [_normalize_header(h) for h in reader.fieldnames]
    header_map = {h: reader.fieldnames[idx] for idx, h in enumerate(headers)}
    if "product_id" not in headers or "co_product_id" not in headers:
        raise ValueError("CSV must include product_id and co_product_id columns.")

    total = 0
    inserted = 0
    skipped = 0
    errors: List[dict] = []
    co_map: Dict[str, Dict[str, int]] = {}

    for row in reader:
        total += 1
        pid = (row.get(header_map.get("product_id")) or "").strip()
        cid = (row.get(header_map.get("co_product_id")) or "").strip()
        if not pid or not cid:
            skipped += 1
            if len(errors) < errors_limit:
                errors.append({"row": total, "error": "Missing product_id/co_product_id"})
            continue
        count_val = row.get(header_map.get("count")) or row.get(header_map.get("qty")) or "1"
        count = _parse_float(str(count_val)) or 1
        co_map.setdefault(pid, {})
        co_map[pid][cid] = co_map[pid].get(cid, 0) + int(count)
        inserted += 1

    return inserted, skipped, total, errors, co_map


def build_product_neighbors(
    co_map: Dict[str, Dict[str, int]],
    embed_fn=embed_texts,
    upsert_fn=upsert_product_embeddings,
) -> int:
    session: Session = SessionLocal()
    try:
        product_ids = list(co_map.keys())
        products = (
            session.query(Product)
            .filter(Product.product_id.in_(product_ids))
            .all()
        )
        product_by_id = {p.product_id: p for p in products}

        documents = []
        ids = []
        metadatas = []
        for pid, neighbors in co_map.items():
            product = product_by_id.get(pid)
            if not product:
                continue
            neighbor_ids = sorted(neighbors.items(), key=lambda x: x[1], reverse=True)
            neighbor_titles = []
            for nid, _ in neighbor_ids[:10]:
                neighbor = product_by_id.get(nid)
                if neighbor:
                    neighbor_titles.append(neighbor.title)
            text = " | ".join(
                [
                    product.title,
                    product.category,
                    product.brand or "",
                    product.keywords or "",
                    "also_bought: " + ", ".join(neighbor_titles),
                ]
            )
            ids.append(product.product_id)
            documents.append(text)
            metadatas.append(
                {
                    "product_id": product.product_id,
                    "category": product.category,
                }
            )

        if not ids:
            return 0

        embeddings = embed_fn(documents)
        upsert_fn(ids=ids, documents=documents, embeddings=embeddings, metadatas=metadatas)
        return len(ids)
    finally:
        session.close()


def also_bought_ml(product: Product, top_k: int = 5) -> List[str]:
    text = " | ".join(
        [
            product.title,
            product.category,
            product.brand or "",
            product.keywords or "",
        ]
    )
    embedding = embed_texts([text])[0]
    try:
        results = query_product_neighbors(embedding, top_k + 1)
        ids = results.get("ids", [[]])[0]
        return [pid for pid in ids if pid != product.product_id][:top_k]
    except Exception:
        return []


def list_products(page: int, page_size: int, sort: str, order: str):
    session: Session = SessionLocal()
    try:
        sort_col = getattr(Product, sort, Product.title)
        ordering = asc(sort_col) if order == "asc" else desc(sort_col)
        total = session.query(Product).count()
        items = (
            session.query(Product)
            .order_by(ordering)
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return items, total
    finally:
        session.close()


def get_product_by_id(product_id: str) -> Optional[Product]:
    session: Session = SessionLocal()
    try:
        return session.query(Product).filter_by(product_id=product_id).first()
    finally:
        session.close()


def get_products_by_ids(product_ids: List[str]) -> List[Product]:
    if not product_ids:
        return []
    session: Session = SessionLocal()
    try:
        return session.query(Product).filter(Product.product_id.in_(product_ids)).all()
    finally:
        session.close()


def search_products(q: str, page: int, page_size: int):
    session: Session = SessionLocal()
    try:
        q_like = f"%{q.lower()}%"
        title_match = func.lower(Product.title).like(q_like)
        keyword_match = func.lower(Product.keywords).like(q_like)
        brand_match = func.lower(Product.brand).like(q_like)
        category_match = func.lower(Product.category).like(q_like)

        score = (
            case((title_match, 3), else_=0)
            + case((keyword_match, 2), else_=0)
            + case((brand_match, 1), else_=0)
            + case((category_match, 1), else_=0)
        )

        base_query = session.query(Product).filter(
            or_(title_match, keyword_match, brand_match, category_match)
        )
        total = base_query.count()
        items = (
            base_query.order_by(desc(score), asc(Product.title))
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return items, total
    finally:
        session.close()


COMPLEMENT_MAP = {
    "keyboard": ["mouse", "mousepad", "headphones", "usb hub", "cleaning kit"],
    "laptop": ["laptop bag", "mouse", "usb-c hub", "external ssd", "cooling pad"],
    "phone": ["case", "screen protector", "charger", "power bank", "earbuds"],
    "monitor": ["hdmi cable", "monitor arm", "keyboard", "mouse", "webcam"],
    "router": ["ethernet cable", "range extender", "network switch", "ups"],
}


def _top_category(category: str) -> str:
    return category.split(">")[0].strip().lower()


def also_bought(product_id: Optional[str], q: Optional[str]) -> List[Product]:
    session: Session = SessionLocal()
    try:
        seed_product = None
        if product_id:
            seed_product = session.query(Product).filter_by(product_id=product_id).first()
        keywords = q.lower() if q else ""
        if seed_product:
            keywords = f"{seed_product.title} {seed_product.category} {seed_product.keywords or ''}".lower()

        target_terms = None
        for key, terms in COMPLEMENT_MAP.items():
            if key in keywords:
                target_terms = terms
                break

        results: List[Product] = []
        if target_terms:
            for term in target_terms:
                like = f"%{term}%"
                match = (
                    session.query(Product)
                    .filter(
                        or_(
                            func.lower(Product.title).like(like),
                            func.lower(Product.keywords).like(like),
                            func.lower(Product.category).like(like),
                        )
                    )
                    .limit(1)
                    .all()
                )
                for item in match:
                    if seed_product and item.product_id == seed_product.product_id:
                        continue
                    results.append(item)
                if len(results) >= 5:
                    break

        if len(results) < 5:
            if seed_product:
                category = _top_category(seed_product.category)
                fallback = (
                    session.query(Product)
                    .filter(func.lower(Product.category).like(f"%{category}%"))
                    .order_by(desc(Product.rating), asc(Product.title))
                    .limit(5)
                    .all()
                )
            else:
                fallback = (
                    session.query(Product)
                    .order_by(desc(Product.rating), asc(Product.title))
                    .limit(5)
                    .all()
                )
            for item in fallback:
                if seed_product and item.product_id == seed_product.product_id:
                    continue
                if item.product_id not in {p.product_id for p in results}:
                    results.append(item)
                if len(results) >= 5:
                    break

        return results[:5]
    finally:
        session.close()


def product_to_dict(product: Product) -> dict:
    return {
        "product_id": product.product_id,
        "title": product.title,
        "category": product.category,
        "brand": product.brand,
        "price": product.price,
        "rating": product.rating,
        "image_url": product.image_url,
        "keywords": product.keywords,
    }
