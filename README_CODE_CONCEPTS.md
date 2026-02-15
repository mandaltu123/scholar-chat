# Code Generator Concepts — Interview Notes

This document explains the code‑generation path used in this project, with concrete examples and detailed interview angles.

## 1) LLM Adapter
**Concept:** Abstract LLM providers behind a unified interface.  
**Why it matters:** You can switch Ollama ↔ llama.cpp without changing UI or API logic.

**Project example**
- AUTO mode tries Ollama first, then llama.cpp  
- Ollama `/api/chat`, llama.cpp `/v1/chat/completions` or `/completion`  
Code: `backend/app/services/llm_client.py`

**Interview angle:** explain the adapter pattern (single `chat()` API), how it enables provider‑agnostic design, and how health checks avoid hard failures during provider downtime.

---

## 2) Code Prompting
**Concept:** Use strict system prompts to enforce code‑only output.  
**Why it matters:** Prevents extra prose and makes outputs copy‑pasteable.

**Project example**
- `/api/code` sets system prompt to return only code  
Code: `backend/app/main.py`

**Interview angle:** highlight how prompt constraints reduce post‑processing and improve UX (developers want code, not explanations).

---

## 3) Output Control
**Concept:** Cap output length to reduce latency and runaway generations.  
**Why it matters:** Local models can be slow or over‑verbose.

**Project example**
- `LLM_MAX_TOKENS` caps response length  
Code: `backend/app/config.py`, `backend/app/main.py`

**Interview angle:** discuss how token limits stabilize response time and reduce GPU/CPU load.

---

## 4) Stateless Code Requests
**Concept:** Each request is independent; no long‑term memory is required.  
**Why it matters:** Simpler security model and predictable outputs.

**Project example**
- `POST /api/code` accepts `{prompt, language}`  
Code: `backend/app/main.py`, `frontend/src/components/CodePanel.tsx`

**Interview angle:** explain why stateless design is safer (no cross‑user leakage) and easier to scale.

---

## 5) Input Sanitization (Practical Consideration)
**Concept:** Treat prompts as untrusted input.  
**Why it matters:** Users can attempt prompt injection or unsafe requests.

**Project example**
- No execution happens server‑side; only text generation  
- The system prompt limits output to code only  

**Interview angle:** emphasize that avoiding code execution keeps the surface area small; mention that stricter policies can be added if needed.

---

## 6) Error Handling
**Concept:** Return clear errors when LLM is down or slow.  
**Why it matters:** Avoids silent failures and helps debugging.

**Project example**
- `/api/code` returns 502 with LLM failure message  
Code: `backend/app/main.py`

**Interview angle:** explain how explicit errors improve reliability and observability.

---

## 7) UI Integration
**Concept:** Dedicated UI for code tasks with copy support.  
**Why it matters:** Improves usability for developer workflows.

**Project example**
- Code Generator tab  
- Copy button + scrollable code block  
Files: `frontend/src/components/CodePanel.tsx`, `frontend/src/App.tsx`

**Interview angle:** explain how UX decisions reduce friction and make outputs immediately reusable.

---

## 8) Multi‑language Support
**Concept:** Allow specifying the target language in the request.  
**Why it matters:** Users may need Python, JS, or TS snippets.

**Project example**
- Language selector in Code Generator UI  
Code: `frontend/src/components/CodePanel.tsx`, `frontend/src/lib/api.ts`

**Interview angle:** discuss how language selection helps steer generation and reduces ambiguity.

---

## 9) Performance Tuning
**Concept:** Tune timeout and retries for local LLM reliability.  
**Why it matters:** Local models can be slow or unavailable.

**Project example**
- `LLM_TIMEOUT_SEC` and `LLM_RETRIES`  
Code: `backend/app/config.py`, `backend/app/services/llm_client.py`

**Interview angle:** explain how retries and timeouts balance robustness vs responsiveness.
