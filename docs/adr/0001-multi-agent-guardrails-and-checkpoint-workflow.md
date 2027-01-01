---
status: accepted
---

# Multi-Agent Guardrails and Checkpoint Workflow

Multiple AI agents (Antigravity, GitHub Copilot, and planned OpenCode) collaborate on `pyschieber`. We standardize all shared rules in `AGENTS.md` (with thin pointers in `CLAUDE.md` and `.github/copilot-instructions.md`), isolate tasks on branches or `git worktree`s instead of editing `master`, distinguish fast `wip:` **Checkpoints** (handoff commits on task branches) from verified **Milestones**, enforce quality gates on `pre-push` (`.githooks/pre-push` via `core.hooksPath`) and CI rather than `pre-commit`, and wire Copilot `sessionStart`/`preToolUse`/`stop` hooks in `.github/hooks/`.

## Considered Options

- **Strict `pre-commit` gates on every commit:** Rejected because blocking incomplete `wip:` commits prevents clean rollback checkpoints when handing off mid-task between agents.
- **Duplicated per-tool instruction files:** Rejected because `CLAUDE.md` had already drifted to unrelated skills-repo instructions while `.github/copilot-instructions.md` and `AGENTS.md` diverged.

## Consequences

- **Enforcement asymmetry:** GitHub Copilot enforces `sessionStart` dirty-tree checks and `preToolUse` command/branch blocks at runtime via `.github/hooks/hooks.json`, whereas Antigravity does not execute `.github/hooks/` automatically and relies on `AGENTS.md` compliance, `.githooks/pre-push`, and GitHub branch protection on `master` / `develop`.
- **Worktree Python resolution:** Because `.venv/` is gitignored in the main clone, `git worktree` checkouts must resolve the shared `.venv` via `git rev-parse --git-common-dir` and run with `PYTHONPATH=.` so editable installs test the worktree's source rather than the main checkout.
- **Full-suite Milestones:** `pre-push` and CI override `pyproject.toml`'s `--testmon` default with `--no-testmon` so Milestones are never accepted on stale testmon caches.
