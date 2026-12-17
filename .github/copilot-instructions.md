# PySchieber Copilot Instructions

Shared repository rules, `.venv` Python usage (including worktree
`PYTHONPATH=.` rules), multi-agent guardrails, prohibited commands, coding
conventions, and validation gates live in [AGENTS.md](../AGENTS.md). Follow
`AGENTS.md` as the canonical source of truth.

## Copilot-Specific Workflow

### Brainstorm, Plan, Work, Compound

- Scale this loop to the task; a one-line fix does not need a formal plan or
  knowledge entry.
- **Brainstorm:** For ambiguous or non-trivial requests, surface assumptions,
  open questions, and viable options before committing to an approach.
- **Plan:** For multi-file or architectural changes, state a short
  implementation and validation plan before editing. Revise it when new
  evidence changes the approach.
- **Work:** Implement only the agreed scope on a task branch or `git worktree`,
  following existing ownership boundaries and `CONTEXT.md` terminology.
- **Compound:** After non-trivial work, record durable architectural decisions
  in `docs/adr/` and session measurements/status/tasks in `knowledge/`. Keep
  `knowledge/INDEX.md` synchronized.

### Workspace Hooks (`.github/hooks/`)

- `sessionStart`: checks for dirty working-tree state / protected branches and
  reconciles `INDEX.md` spokes (`check_area_indexes.py`,
  `check_knowledge_index.py`).
- `preToolUse`: blocks destructive git/shell/`--no-verify`/non-`.venv` `pip`
  commands, direct edits on `master`/`develop`, and edits over uncommitted
  changes from a prior session.
- `stop`: runs `check_compound_step.py` as a non-blocking reminder for
  `knowledge/` notes after non-trivial changes.

### Completion Checklist

- [ ] Changes live on a task branch or `git worktree` (not `master`/`develop`).
- [ ] Type annotations and docstrings are complete and synchronized.
- [ ] `ruff format --check .`, `ruff check .`, and `mypy pyschieber` pass.
- [ ] `pytest --no-testmon` passes for Milestone commits.
- [ ] Spoke `INDEX.md` checks pass without `_(needs a description)_` gaps.
- [ ] Handoff is committed (`wip(<scope>): ...` for Checkpoints, clean commits
      for Milestones).
