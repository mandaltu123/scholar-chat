from __future__ import annotations

import logging
import time
from functools import lru_cache
from typing import List, Dict, Optional

import requests

from app.config import get_settings

logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.mode = self._resolve_mode()

    def _resolve_mode(self) -> str:
        mode = self.settings.llm_mode.upper()
        if mode in {"OLLAMA", "LLAMACPP"}:
            return mode
        if self._check_ollama():
            return "OLLAMA"
        if self._check_llama_cpp():
            return "LLAMACPP"
        return "NONE"

    def _check_ollama(self) -> bool:
        try:
            url = f"{self.settings.ollama_base_url}/api/tags"
            resp = requests.get(url, timeout=2)
            return resp.status_code < 400
        except Exception:
            return False

    def _check_llama_cpp(self) -> bool:
        try:
            url = f"{self.settings.llama_cpp_base_url}/health"
            resp = requests.get(url, timeout=2)
            if resp.status_code < 400:
                return True
        except Exception:
            pass
        try:
            url = f"{self.settings.llama_cpp_base_url}/v1/models"
            resp = requests.get(url, timeout=2)
            return resp.status_code < 400
        except Exception:
            return False

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.2, max_tokens: int = 512) -> str:
        if self.mode == "OLLAMA":
            return self._chat_ollama(messages, temperature, max_tokens)
        if self.mode == "LLAMACPP":
            return self._chat_llama_cpp(messages, temperature, max_tokens)
        raise RuntimeError(
            "No LLM server reachable. Start Ollama or llama.cpp and set "
            "OLLAMA_BASE_URL or LLAMA_CPP_BASE_URL. You can also set LLM_MODE."
        )

    def _chat_ollama(self, messages: List[Dict[str, str]], temperature: float, max_tokens: int) -> str:
        url = f"{self.settings.ollama_base_url}/api/chat"
        payload = {
            "model": self.settings.ollama_model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        last_exc: Optional[Exception] = None
        attempts = max(1, self.settings.llm_retries + 1)
        for attempt in range(attempts):
            try:
                resp = requests.post(
                    url, json=payload, timeout=self.settings.llm_timeout_sec
                )
                if resp.status_code >= 400:
                    raise RuntimeError(
                        f"Ollama error: {resp.status_code} {resp.text}"
                    )
                data = resp.json()
                return data.get("message", {}).get("content", "")
            except Exception as exc:
                last_exc = exc
                if attempt < attempts - 1:
                    time.sleep(1.0 + attempt)
                    continue
                break
        raise RuntimeError(
            "Ollama request failed or timed out. Ensure Ollama is running "
            f"at {self.settings.ollama_base_url} and the model "
            f"'{self.settings.ollama_model}' is available."
        ) from last_exc

    def _chat_llama_cpp(self, messages: List[Dict[str, str]], temperature: float, max_tokens: int) -> str:
        if self.settings.llama_cpp_openai_compat:
            url = f"{self.settings.llama_cpp_base_url}/v1/chat/completions"
            payload = {
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            if self.settings.llama_cpp_model:
                payload["model"] = self.settings.llama_cpp_model
            try:
                resp = requests.post(url, json=payload, timeout=self.settings.llm_timeout_sec)
            except requests.exceptions.RequestException as exc:
                raise RuntimeError(
                    "llama.cpp request failed or timed out. Ensure llama.cpp is running "
                    f"at {self.settings.llama_cpp_base_url}."
                ) from exc
            if resp.status_code >= 400:
                raise RuntimeError(f"llama.cpp error: {resp.status_code} {resp.text}")
            data = resp.json()
            return data.get("choices", [{}])[0].get("message", {}).get("content", "")

        url = f"{self.settings.llama_cpp_base_url}/completion"
        prompt = _chat_messages_to_prompt(messages)
        payload = {
            "prompt": prompt,
            "temperature": temperature,
            "n_predict": max_tokens,
        }
        try:
            resp = requests.post(url, json=payload, timeout=self.settings.llm_timeout_sec)
        except requests.exceptions.RequestException as exc:
            raise RuntimeError(
                "llama.cpp request failed or timed out. Ensure llama.cpp is running "
                f"at {self.settings.llama_cpp_base_url}."
            ) from exc
        if resp.status_code >= 400:
            raise RuntimeError(f"llama.cpp error: {resp.status_code} {resp.text}")
        data = resp.json()
        return data.get("content", "")


def _chat_messages_to_prompt(messages: List[Dict[str, str]]) -> str:
    parts = []
    for message in messages:
        role = message.get("role", "user")
        content = message.get("content", "")
        parts.append(f"{role.upper()}: {content}")
    parts.append("ASSISTANT:")
    return "\n".join(parts)


@lru_cache
def get_llm_client() -> LLMClient:
    return LLMClient()
