"""Copilot runtime guardrails for sessionStart and preToolUse events."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

PROTECTED_BRANCHES = frozenset({"master", "develop"})
SESSION_STATE_PATH = Path(".github/hooks/.session_state.json")

EDIT_TOOL_NAMES = frozenset(
    {
        "create_file",
        "edit_file",
        "write_file",
        "replace_string_in_file",
        "multi_replace_string_in_file",
        "insert_edit_into_file",
    }
)

SAFE_DELETE_TARGETS = frozenset(
    {
        "build",
        "dist",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "__pycache__",
        "tmp",
        "temp",
    }
)

COMMAND_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"\bgit\s+push\b[^\n;|&]*(?:--force\b|-f\b)", re.IGNORECASE),
        "Blocked force-push (`git push --force` / `-f`).",
    ),
    (
        re.compile(r"\bgit\s+reset\b[^\n;|&]*--hard\b", re.IGNORECASE),
        "Blocked destructive `git reset --hard`.",
    ),
    (
        re.compile(
            r"\bgit\s+clean\b[^\n;|&]*(?:--force\b|-[a-zA-Z]*f[a-zA-Z]*)",
            re.IGNORECASE,
        ),
        "Blocked destructive `git clean -f`.",
    ),
    (
        re.compile(r"\bgit\s+branch\b[^\n;|&]*\s-D\b"),
        "Blocked force branch deletion (`git branch -D`).",
    ),
    (
        re.compile(
            r"\bgit\s+(?:checkout\s+--\s+\.|restore\s+(?:--worktree\s+)?\.)",
            re.IGNORECASE,
        ),
        "Blocked discarding working tree changes (`git checkout -- .` / `git restore .`).",
    ),
    (
        re.compile(r"--no-verify\b|\bgit\s+commit\b[^\n;|&]*\s-n\b", re.IGNORECASE),
        "Blocked git hook bypass (`--no-verify` / `git commit -n`).",
    ),
    (
        re.compile(
            r"\bgit\s+push\b[^\n;|&]*\b(?:master|develop)\b",
            re.IGNORECASE,
        ),
        "Blocked direct `git push` targeting protected branch `master` or `develop`.",
    ),
)

PIP_INSTALL_RE = re.compile(
    r"(?:^|[;&|]\s*)(?:pip3?|python(?:3(?:\.\d+)?)?)\s+(?:-m\s+pip\s+)?install\b",
    re.IGNORECASE,
)
VENV_PIP_RE = re.compile(
    r"(?:\.venv[/\\](?:Scripts|bin)[/\\]python(?:\.exe)?\s+-m\s+pip\s+install"
    r"|\.venv[/\\](?:Scripts|bin)[/\\]pip(?:\.exe)?\s+install)",
    re.IGNORECASE,
)
RM_RF_RE = re.compile(
    r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f[a-zA-Z]*\s+([^\n;|&]+)"
    r"|\brm\s+-[a-zA-Z]*f[a-zA-Z]*r[a-zA-Z]*\s+([^\n;|&]+)"
    r"|\bRemove-Item\b[^\n;|&]*-Recurse[^\n;|&]*-Force\b[^\n;|&]*"
    r"|\bRemove-Item\b[^\n;|&]*-Force[^\n;|&]*-Recurse\b[^\n;|&]*",
    re.IGNORECASE,
)


def _git_output(args: list[str], cwd: Path) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def get_current_branch(repo_root: Path) -> str:
    """Return the active branch name, or ``HEAD`` when detached."""
    return _git_output(["rev-parse", "--abbrev-ref", "HEAD"], repo_root).strip()


def get_dirty_paths(repo_root: Path) -> list[str]:
    """Return workspace-relative dirty paths from ``git status --porcelain``."""
    output = _git_output(["status", "--porcelain"], repo_root)
    paths: list[str] = []
    for raw_line in output.splitlines():
        if len(raw_line) < 4:
            continue
        path_part = raw_line[3:].strip()
        if " -> " in path_part:
            path_part = path_part.split(" -> ", 1)[1]
        normalized = path_part.replace("\\", "/")
        if normalized.endswith((".session_state.json", ".last_compound_check")):
            continue
        paths.append(normalized)
    return sorted(paths)


def _is_safe_delete_command(command: str) -> bool:
    """Allow recursive force delete only when every target is a known cache/build dir."""
    if "Remove-Item" in command:
        return any(
            f"\\{safe}" in command or f"/{safe}" in command or f" {safe}" in command
            for safe in SAFE_DELETE_TARGETS
        )
    for match in RM_RF_RE.finditer(command):
        arg_text = (match.group(1) or match.group(2) or "").strip()
        tokens = [t.strip("\"'") for t in arg_text.split() if not t.startswith("-")]
        if not tokens:
            return False
        for token in tokens:
            leaf = Path(token).name
            if leaf not in SAFE_DELETE_TARGETS:
                return False
    return True


def check_command_policy(command: str, current_branch: str) -> str | None:
    """Return a denial reason if ``command`` violates repository safety rules."""
    for pattern, reason in COMMAND_RULES:
        if pattern.search(command):
            return reason

    if (
        re.match(r"^\s*git\s+push(?:\s|$)", command)
        and current_branch in PROTECTED_BRANCHES
    ):
        return (
            f"Blocked `git push` while checked out on protected branch "
            f"`{current_branch}`."
        )

    if PIP_INSTALL_RE.search(command) and not VENV_PIP_RE.search(command):
        return (
            "Blocked `pip install` outside `.venv`. Use `.venv\\Scripts\\python.exe "
            "-m pip install` (or `.venv/bin/python -m pip install`)."
        )

    if RM_RF_RE.search(command) and not _is_safe_delete_command(command):
        return (
            "Blocked recursive force deletion outside approved build/cache directories."
        )

    return None


def _extract_command(tool_input: Any) -> str | None:
    """Extract a shell command string from Copilot tool input."""
    if isinstance(tool_input, str):
        return tool_input
    if isinstance(tool_input, dict):
        for key in ("command", "cmd", "script", "input"):
            value = tool_input.get(key)
            if isinstance(value, str) and value.strip():
                return value
    return None


def evaluate_pre_tool_use(
    payload: dict[str, Any], repo_root: Path
) -> dict[str, Any] | None:
    """Evaluate a ``preToolUse`` JSON payload and return a deny response if blocked."""
    tool_name = str(payload.get("toolName") or payload.get("tool_name") or "").lower()
    tool_input = payload.get("toolInput") or payload.get("tool_input") or {}
    branch = get_current_branch(repo_root)

    command = _extract_command(tool_input)
    if command is not None:
        if reason := check_command_policy(command, branch):
            return _deny_response(reason)
        return None

    if tool_name in EDIT_TOOL_NAMES or "edit" in tool_name or "write" in tool_name:
        if branch in PROTECTED_BRANCHES:
            return _deny_response(
                f"Direct file edits on protected branch `{branch}` are blocked. "
                "Create a task branch or `git worktree` first."
            )

        state_file = repo_root / SESSION_STATE_PATH
        if state_file.exists():
            try:
                state = json.loads(state_file.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                state = {}
            prior_dirty = set(state.get("dirty_paths") or [])
            if state.get("started_dirty") and prior_dirty:
                still_dirty = prior_dirty & set(get_dirty_paths(repo_root))
                if still_dirty:
                    return _deny_response(
                        "Workspace started with uncommitted changes from a prior "
                        f"session ({', '.join(sorted(still_dirty)[:5])}). Ask the user "
                        "to checkpoint/commit first or use a separate `git worktree`."
                    )

    return None


def _deny_response(reason: str) -> dict[str, Any]:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def run_session_start(repo_root: Path) -> dict[str, Any] | None:
    """Record initial git state and emit warnings if protected or dirty."""
    branch = get_current_branch(repo_root)
    dirty_paths = get_dirty_paths(repo_root)
    state = {
        "branch": branch,
        "started_dirty": bool(dirty_paths),
        "dirty_paths": dirty_paths,
    }
    state_file = repo_root / SESSION_STATE_PATH
    state_file.parent.mkdir(parents=True, exist_ok=True)
    state_file.write_text(json.dumps(state, indent=2), encoding="utf-8")

    warnings: list[str] = []
    if branch in PROTECTED_BRANCHES:
        warnings.append(
            f"GUARDRAIL: Active branch is `{branch}`. Create a task branch or "
            "`git worktree` before making edits."
        )
    if dirty_paths:
        preview = ", ".join(dirty_paths[:10])
        suffix = f" (+{len(dirty_paths) - 10} more)" if len(dirty_paths) > 10 else ""
        warnings.append(
            "GUARDRAIL: Workspace has uncommitted changes from a prior session "
            f"({preview}{suffix}). Stop and ask the user before editing, or open "
            "a fresh `git worktree`."
        )

    if not warnings:
        return None
    return {
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": "\n".join(warnings),
        }
    }


def main(argv: list[str] | None = None) -> int:
    """Dispatch Copilot lifecycle guardrail checks."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("event", choices=("session-start", "pre-tool-use"))
    args = parser.parse_args(argv)

    repo_root = Path.cwd()
    if args.event == "session-start":
        if output := run_session_start(repo_root):
            print(json.dumps(output))
        return 0

    raw_stdin = "" if sys.stdin.isatty() else sys.stdin.read().strip()
    if not raw_stdin:
        return 0
    try:
        payload = json.loads(raw_stdin)
    except json.JSONDecodeError:
        return 0
    if not isinstance(payload, dict):
        return 0

    if decision := evaluate_pre_tool_use(payload, repo_root):
        print(json.dumps(decision))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
