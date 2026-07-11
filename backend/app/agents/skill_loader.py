
"""
skill_loader.py — loads Agent 1's rulebook (skills/visualization_rules.md).

Purpose:
    Reads the skill markdown once, caches it, and hands it to Agent 1 verbatim
    as part of its system prompt.

Public interface:
    1. load() -> str            — full skill file contents (cached).
    2. SkillFileNotFoundError   — raised if the file is missing.

Consumes:  backend/skills/visualization_rules.md
Produces:  str (markdown)
Used by:   agents/agent1_analyst.py
Depends on: stdlib only

Owner: RahafALmanaseer
"""

from functools import lru_cache
from pathlib import Path


SKILL_FILE_PATH = (
    Path(__file__).resolve().parents[2]
    / "skills"
    / "visualization_rules.md"
)


class SkillFileNotFoundError(Exception):
    """Raised when skills/visualization_rules.md is missing."""


@lru_cache(maxsize=1)
def load() -> str:
    """Return the skill file contents after reading it once.

    Returns:
        The full markdown text from visualization_rules.md.

    Raises:
        SkillFileNotFoundError: If the skill file does not exist.
    """
    try:
        return SKILL_FILE_PATH.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SkillFileNotFoundError(
            f"Skill file not found: {SKILL_FILE_PATH}"
        ) from exc
