
"""
test_skill_loader.py — tests for the Agent 1 skill file loader.

Purpose:
    Verify that the visualization skill file is loaded successfully,
    cached correctly, and raises SkillFileNotFoundError when missing.

Consumes:
    app.agents.skill_loader

Produces:
    Pytest assertions.

Owner: RahafALmanaseer
"""

from pathlib import Path

import pytest

import app.agents.skill_loader as skill_loader
from app.agents.skill_loader import (
    SkillFileNotFoundError,
    load,
)


def test_load_returns_markdown() -> None:
    """Verify that the skill loader returns markdown content."""
    load.cache_clear()

    content = load()

    assert isinstance(content, str)
    assert len(content) > 0
    assert "Visualization" in content


def test_load_uses_cache() -> None:
    """Verify that repeated calls return the cached content."""
    load.cache_clear()

    first = load()
    second = load()

    assert first == second


def test_load_missing_file_raises_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify that a missing skill file raises SkillFileNotFoundError."""
    load.cache_clear()

    monkeypatch.setattr(
        skill_loader,
        "SKILL_FILE_PATH",
        Path("missing_visualization_rules.md"),
    )

    with pytest.raises(SkillFileNotFoundError):
        load()

    load.cache_clear()

