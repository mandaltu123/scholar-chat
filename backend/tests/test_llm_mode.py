from app.services.llm_client import LLMClient
from app.config import get_settings


def test_llm_mode_auto_prefers_ollama(monkeypatch):
    settings = get_settings()
    settings.llm_mode = "AUTO"

    monkeypatch.setattr(LLMClient, "_check_ollama", lambda self: True)
    monkeypatch.setattr(LLMClient, "_check_llama_cpp", lambda self: True)
    client = LLMClient()
    assert client.mode == "OLLAMA"


def test_llm_mode_auto_falls_back_llama_cpp(monkeypatch):
    settings = get_settings()
    settings.llm_mode = "AUTO"

    monkeypatch.setattr(LLMClient, "_check_ollama", lambda self: False)
    monkeypatch.setattr(LLMClient, "_check_llama_cpp", lambda self: True)
    client = LLMClient()
    assert client.mode == "LLAMACPP"


def test_llm_mode_forced(monkeypatch):
    settings = get_settings()
    settings.llm_mode = "LLAMACPP"
    monkeypatch.setattr(LLMClient, "_check_ollama", lambda self: False)
    monkeypatch.setattr(LLMClient, "_check_llama_cpp", lambda self: False)
    client = LLMClient()
    assert client.mode == "LLAMACPP"
