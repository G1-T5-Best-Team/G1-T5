"""
conftest.py — shared pytest fixtures: sample transcripts, FakeLLMClient, db_session.

Purpose:
    Everything unit tests share. FakeLLMClient mirrors agents/llm_client.LLMClient
    but returns canned tool calls / canned text so NO unit test ever talks to
    real Ollama. Filled in the "fixtures & mocks" bootstrap step.

Public interface (fixtures):
    1. sample_transcript_txt / _md / _xml / _json — raw sample file contents.
    2. fake_llm    — FakeLLMClient instance with canned responses.
    3. db_session  — throwaway database session for tests.

Consumes:  data/samples/*
Produces:  pytest fixtures
Used by:   every backend test module
Depends on: pytest, agents/llm_client.py (interface only)

Owner: HyperPacket
"""
