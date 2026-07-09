"""
config.py — typed application settings; the ONLY file that reads env vars.

Purpose:
    Loads every environment variable (see .env.example) via pydantic-settings.
    Nothing else in the codebase reads os.environ — modules import get_settings().
    Filled in the "Docker + environment" bootstrap step.

Public interface:
    1. Settings        — DATABASE_URL, OLLAMA_HOST, OLLAMA_MODEL, EMBEDDING_MODEL, TOP_K.
    2. get_settings()  — cached Settings instance.

Consumes:  environment variables / .env file
Produces:  Settings object
Used by:   db/database.py, rag/*, agents/llm_client.py, services/*
Depends on: pydantic-settings

Owner: HyperPacket
"""
