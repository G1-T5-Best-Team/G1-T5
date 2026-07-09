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


class SkillFileNotFoundError(Exception):
    """Raised when skills/visualization_rules.md is missing."""


def load() -> str:
    """Return the skill file contents (read once, then cached).

    Returns:
        The full markdown text.

    Raises:
        SkillFileNotFoundError: If the file does not exist.
    """
    raise NotImplementedError
