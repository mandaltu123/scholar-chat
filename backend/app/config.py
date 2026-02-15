import os
from pathlib import Path
from typing import Optional
from functools import lru_cache
from pydantic import Field, AliasChoices
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BASE_DIR.parent
DEFAULT_DATA_DIR = BASE_DIR / "data"
DEFAULT_PAPERS_DIR = DEFAULT_DATA_DIR / "papers"
DEFAULT_CHROMA_DIR = DEFAULT_DATA_DIR / "chroma"
DEFAULT_INDEX_FILE = DEFAULT_PAPERS_DIR / "index.json"


class Settings(BaseSettings):
    app_name: str = "Research Paper Chatbot"
    env: str = Field("dev", env="APP_ENV")
    cors_origins: str = Field(
        "http://localhost:5173,http://127.0.0.1:5173", env="CORS_ORIGINS"
    )
    request_id_header: str = "X-Request-Id"

    data_dir: str = Field(str(DEFAULT_DATA_DIR), env="DATA_DIR")
    papers_dir: str = Field(str(DEFAULT_PAPERS_DIR), env="PAPERS_DIR")
    chroma_persist_dir: str = Field(str(DEFAULT_CHROMA_DIR), env="CHROMA_PERSIST_DIR")
    papers_index_file: str = Field(
        str(DEFAULT_INDEX_FILE), env="PAPERS_INDEX_FILE"
    )
    products_db_url: str = Field(
        "mysql+pymysql://root:Root%40123@127.0.0.1:3306/products_db",
        env="PRODUCTS_DB_URL",
    )

    max_upload_mb: int = Field(50, env="MAX_UPLOAD_MB")

    embedding_model: str = Field(
        "sentence-transformers/all-MiniLM-L6-v2", env="EMBEDDING_MODEL"
    )

    landingai_api_key: Optional[str] = Field(None, env="LANDINGAI_API_KEY")
    landingai_endpoint: Optional[str] = Field(None, env="LANDINGAI_ENDPOINT")
    landingai_mock: bool = Field(True, env="LANDINGAI_MOCK")

    llm_mode: str = Field("AUTO", env="LLM_MODE")
    ollama_base_url: str = Field(
        "http://127.0.0.1:11434",
        validation_alias=AliasChoices("OLLAMA_BASE_URL", "OLLAMA_URL"),
    )
    ollama_model: str = Field("llama3.1:latest", env="OLLAMA_MODEL")

    llama_cpp_base_url: str = Field(
        "http://127.0.0.1:8080", env="LLAMA_CPP_BASE_URL"
    )
    llama_cpp_model: Optional[str] = Field(None, env="LLAMA_CPP_MODEL")
    llama_cpp_openai_compat: bool = Field(
        True, env="LLAMA_CPP_OPENAI_COMPAT"
    )

    chunk_tokens: int = Field(800, env="CHUNK_TOKENS")
    overlap_tokens: int = Field(120, env="OVERLAP_TOKENS")
    default_top_k: int = Field(8, env="DEFAULT_TOP_K")
    max_context_chars: int = Field(6000, env="MAX_CONTEXT_CHARS")
    llm_max_tokens: int = Field(256, env="LLM_MAX_TOKENS")
    llm_timeout_sec: int = Field(
        60, validation_alias=AliasChoices("LLM_TIMEOUT_SEC", "OLLAMA_TIMEOUT")
    )
    llm_retries: int = Field(
        0, validation_alias=AliasChoices("LLM_RETRIES", "OLLAMA_RETRIES")
    )

    model_config = SettingsConfigDict(
        env_file=os.environ.get("ENV_FILE", str(REPO_DIR / ".env")),
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
