# Product Search Concepts — Interview Notes

This document explains the product search pipeline and the “also bought” logic, plus how to evolve it into an ML‑driven recommender.

## 1) Storage Layer (MySQL)
**Concept:** Use a relational store for catalog data and pagination.  
**Why it matters:** Product catalogs need indexed filters, sorting, and paging.

**Project example**
- Products stored in MySQL using SQLAlchemy  
- Indexed columns: `title`, `category`, `brand`  
Code: `backend/app/services/products.py`

**Interview angle:** emphasize why relational storage is ideal for structured catalog data and fast server‑side pagination.

---

## 2) Search + Ranking (Lexical)
**Concept:** Lexical search uses string matching and ranking rules.  
**Why it matters:** It’s deterministic, fast, and easy to debug.

**Project example**
- `/api/products/search` matches `title`, `keywords`, `brand`, `category`  
- Ranking: title > keywords > brand/category  
Code: `backend/app/services/products.py`

**Interview angle:** show how you balance simplicity with relevance before adding ML.

---

## 3) ML‑Driven “Also Bought” (Implemented Path)
**Concept:** Learn item‑item similarity from co‑purchase or session data.  
**Why it matters:** ML captures real behavioral affinity beyond rules.

**Project implementation**
- Upload co‑purchase CSV: `/api/products/upload-copurchases`  
- Build item embeddings from product text + co‑purchase neighbors  
- Store embeddings in Chroma collection `product_neighbors`  
- `/api/products/also-bought` queries nearest neighbors

**How it works in production**
1) Collect purchase/session logs  
2) Build co‑purchase pairs and counts  
3) Train item embeddings offline (daily batch)  
4) Store vectors in ChromaDB  
5) `/api/products/also-bought` queries neighbors by item_id

**Interview angle:** explain why item‑item co‑purchase embeddings capture real behavioral affinity.

---

## 4) Co‑Purchase Data Creation
**Concept:** Co‑purchase pairs are derived from carts or sessions.  
**Why it matters:** Recommendations are only as good as the underlying interactions.

**How the CSV is formed**
- For each order, generate all product pairs in the same cart  
- Aggregate counts across orders  
- Store as `product_id, co_product_id, count`

**Interview angle:** describe data pipelines and batch processing for recency.

---

## 5) Evaluation
**Concept:** Recommenders must be measured objectively.  
**Why it matters:** Without metrics, improvements are unverified.

**Typical metrics**
- Offline: Recall@K, NDCG@K  
- Online: CTR, conversion rate, add‑to‑cart lift

**Interview angle:** explain how you’d validate ML uplift.

---

