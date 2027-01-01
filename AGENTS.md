# PySchieber Agent Instructions

This file is the canonical source of rules and guardrails for all AI agents
(Antigravity, GitHub Copilot, OpenCode, and others) working in `pyschieber`.

## Python Environment & Worktrees

- **Always use the repository virtual environment** instead of bare `python` or
  `pip`:
  - Windows: `.venv\Scripts\python.exe`
  - Linux/macOS: `.venv/bin/python`
- **Git worktree rule:** `.venv/` is gitignored and lives in the main clone.
  When working in a `git worktree`, resolve the main `.venv` via
  `git rev-parse --git-common-dir` and run with `PYTHONPATH=.` (from the
  worktree root) so editable installs never import `pyschieber` from a sibling
  checkout.
- Never run `pip install` outside `.venv`. Do not add dependencies without
  updating `pyproject.toml` and getting explicit approval.

## Multi-Agent Guardrails & Rollback Workflow

1. **Never develop directly on `master` (or `develop`).**
   Create or switch to a dedicated task branch (`feat/...`, `fix/...`,
   `chore/...`). When multiple agents work in parallel, each agent must use its
   own `git worktree`.
2. **Pre-flight dirty-tree check before editing:**
   Run `git status --porcelain` before modifying any file. If uncommitted
   changes from a prior session/agent exist on the checkout, **stop and ask the
   user** (or open a fresh `git worktree`) instead of editing over them.
3. **Commit before handoff (Checkpoints vs. Milestones):**
   - **Checkpoint** (incomplete handoff before switching agents): commit on your
     task branch with a structured message:
     `wip(<scope>): <what works / what fails / exact next step>`
     Never push `wip:` commits to `master` or `develop`.
   - **Milestone** (ready to push or merge): clean commits passing
     `ruff format --check .`, `ruff check .`, `mypy pyschieber`,
     `pytest --no-testmon`, and `INDEX.md` sync.
4. **Explicit staging & secret/artifact hygiene:**
   Stage specific paths (`git add <paths>`); never blindly run `git add -A`.
   Never commit `.env`, credentials, private keys, or unintended binary/pickle
   artifacts.
5. **Prohibited destructive & bypass commands:**
   - Never run `git push --force` / `-f`, `git reset --hard`, `git clean -fd`,
     `git branch -D`, `git checkout -- .`, or `git restore .` without explicit
     user confirmation.
   - Never push directly to `master` or `develop` from an agent session.
   - Never pass `--no-verify` to bypass git hooks.
   - Never run recursive delete commands (`rm -rf`, `Remove-Item -Recurse -Force`)
     outside build/cache directories.

## Git Hooks Onboarding

This repository tracks local git hooks in `.githooks/` (currently `pre-push`
only, keeping `wip:` checkpoint commits friction-free). Activate once per clone:

```powershell
git config core.hooksPath .githooks
```

## Coding & Architecture Standards

- Support Python `>=3.12`; prefer simple, explicit standard-library solutions
  and preserve `pyschieber/` public APIs unless a breaking change is requested.
- Complete type annotations on new/modified functions, methods, and public
  attributes (avoid `Any` unless unavoidable; use `typing.Self` where helpful).
- Keep concise docstrings synchronized with code for modules, classes,
  functions, and methods.
- Separate business logic from I/O; fail fast with specific exceptions; use
  `logging` for diagnostics (`print` only for intentional CLI output).
- Prefer concrete classes and composition; use `Protocol` for capability
  boundaries and `@dataclass(slots=True/frozen=True)` when clarity improves.

## Formatting, Linting, Types & Testing

- `pyproject.toml` is the source of truth for Ruff, pytest, and mypy.
- Iterate quickly with focused tests (testmon is enabled in `pyproject.toml`):
  - `pytest tests/test_game.py`
- Before declaring a **Milestone** ready or pushing:
  - `.venv\Scripts\python.exe -m ruff format --check .`
  - `.venv\Scripts\python.exe -m ruff check .`
  - `.venv\Scripts\python.exe -m mypy pyschieber`
  - `.venv\Scripts\python.exe -m pytest --no-testmon`

## Domain Vocabulary, ADRs & Knowledge

- **Domain glossary:** Read `CONTEXT.md` at the repo root before changing
  Schieber/player logic. Keep `CONTEXT.md` strictly for Schieber game/player
  domain terms (never workflow or tooling terms).
- **Architecture decisions:** Record hard-to-reverse architectural or workflow
  decisions in `docs/adr/` (`NNNN-slug.md`). See `docs/agents/domain.md`.
- **Session compound notes:** Record non-trivial measurements, status, or
  tasks under `knowledge/` and keep `knowledge/INDEX.md` synchronized.
- **Hub-and-spoke indexes:** Keep `INDEX.md` files in `docs/`, `benchmark/`,
  `knowledge/`, `pyschieber/`, and `tests/` synchronized via
  `.github/hooks/check_area_indexes.py --check`.
