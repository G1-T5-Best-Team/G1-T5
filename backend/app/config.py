"""
config.py — typed application settings; the ONLY file that reads env vars.

Purpose:
    Loads every environment variable (see .env.example) via pydantic-settings,
    with a .env file fallback for local dev. Nothing else in the codebase reads
    os.environ — modules call get_settings().

Public interface:
    1. Settings        — DATABASE_URL, OLLAMA_HOST, OLLAMA_MODEL, EMBEDDING_MODEL, TOP_K.
    2. get_settings()  — cached Settings instance.

Consumes:  environment variables / .env file
Produces:  Settings object
Used by:   db/database.py, rag/*, agents/llm_client.py, services/*
Depends on: pydantic-settings

Owner: HyperPacket
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, loaded from env vars (or .env in local dev).

    Attributes:
        database_url: SQLAlchemy URL for Postgres+pgvector.
        ollama_host: Base URL of the Ollama server.
        ollama_model: Chat model for both agents (must support tool calling,
            or llm_client falls back to JSON mode).
        embedding_model: Ollama embedding model for chunks/queries.
        top_k: Default number of chunks retrieved per query.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://app:app@localhost:5432/meetings"
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b-instruct"
    embedding_model: str = "nomic-embed-text"
    top_k: int = 6


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide cached Settings instance.

    Returns:
        Settings populated from the environment (and .env if present).
    """
    return Settings()
