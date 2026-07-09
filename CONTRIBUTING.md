# Contributing — G1-T5 Team Rulebook

These rules exist so all four of us **and our AI assistants** produce
identical-looking code. **Paste the "Rules for AI coding agents" section into
any AI assistant you use before coding.**

---

## Rules for AI coding agents (and humans)

1. **File header docstring (mandatory).** Every code file starts with a module
   docstring (TS: block comment) that fully explains the file so nobody needs
   to read the code:
   - one-paragraph purpose,
   - a numbered list of every public function/class with a one-line explanation,
   - inputs it consumes and outputs it produces,
   - which files depend on it / it depends on.
   Update the header whenever the file changes.
2. **Every function/method has a docstring**: what it does, `Args:`,
   `Returns:`, `Raises:`. Google style. (TS: JSDoc on every export.)
3. **Type hints on every signature** (Python). Explicit types in TypeScript —
   no `any` unless justified in a comment.
4. **Naming:** `snake_case` functions/variables, `PascalCase` classes and React
   components, `UPPER_SNAKE` constants, file names `snake_case.py` / `PascalCase.tsx`.
5. **Small units:** one responsibility per function; if a function exceeds
   ~40 lines, split it.
6. **No magic values** — named constants at the top of the file or in
   `config.py`. Only `config.py` reads env vars (frontend: `import.meta.env`
   only in `client.ts`).
7. **Errors:** raise specific exceptions; never bare `except:`; only the API
   layer converts exceptions to HTTP responses.
8. **Contracts are frozen:** the block envelope, payload schemas, API routes,
   and DB schema change only via a PR approved by @HyperPacket.
9. **Stay in your lane:** edit only files you own (see the `Owner:` line in
   each file header and your issues). Need a change elsewhere? Ask the owner
   or open an issue.
10. **Tests:** every new module gets a matching `tests/test_*.py`; run
    `ruff check` + `pytest` (frontend: `npm run lint` + `npm run build`)
    locally before pushing. Unit tests use `FakeLLMClient`, never live Ollama.
11. **Comments explain WHY, not what.** The header docstring plus good names
    make "what" obvious.
12. **Organized explanations:** when listing anything in docstrings or docs,
    use numbered lists, not prose walls.

## File header template (Python — adapt to a TS block comment)

```python
"""
<filename> — <one-line purpose>.

Purpose:
    <2–4 lines: what this file is responsible for and where it sits in the pipeline.>

Public interface:
    1. func_a(x) -> Y     — <one line>.
    2. ClassB             — <one line>.

Consumes:  <input types / files / tables>
Produces:  <output types / side effects>
Used by:   <modules that import this>
Depends on:<modules this imports>
"""
```

---

## Git workflow

1. `main` is protected: no direct pushes, PRs only, 1 approving review
   (@HyperPacket, or delegated for small frontend-only PRs).
2. One branch per person, all your work lives there:
   @HyperPacket → `keystone` · @OMARSALMAN1510 → `vista` ·
   @ranoomalkaabneh-ui → `intake` · @RahafALmanaseer → `prism`.
   No other branches.
3. Commit and push after **every** completed task. Open a PR from your branch
   into `main` per finished task area; after it merges, merge `main` back into
   your branch and keep working on the same branch.
4. One logical change per PR; keep PRs under ~400 changed lines where possible.
5. PR description follows the template (what / why / how tested / screenshots
   for UI / contract changes).
6. Merge `main` into your branch **before** opening a PR — you resolve your
   own conflicts.
7. Contracts (block envelope, payloads, API routes, DB schema), migrations,
   and CI config change only via a @HyperPacket-approved PR.
8. Commit messages: `area: imperative summary` →
   `ingestion: merge consecutive same-speaker turns`.
