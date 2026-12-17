"""Unit tests for pre-push, Copilot guardrail, and index verification hooks."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_module(name: str, rel_path: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


guardrail_hooks = _load_module("guardrail_hooks", ".github/hooks/guardrail_hooks.py")
pre_push = _load_module("run_pre_push_checks", ".githooks/run_pre_push_checks.py")
area_indexes = _load_module("check_area_indexes", ".github/hooks/check_area_indexes.py")


@pytest.mark.parametrize(
    "command",
    [
        "git push --force origin feat/test",
        "git push -f",
        "git reset --hard HEAD~1",
        "git clean -fd",
        "git branch -D old-branch",
        "git checkout -- .",
        "git commit --no-verify -m 'msg'",
        "git commit -n -m 'msg'",
        "git push origin master",
        "git push origin develop",
        "pip install requests",
        "python -m pip install pytest",
        "rm -rf pyschieber",
        "Remove-Item pyschieber -Recurse -Force",
    ],
)
def test_check_command_policy_blocks_destructive_commands(command: str) -> None:
    """Ensure dangerous git, bypass, delete, and non-venv pip commands are blocked."""
    reason = guardrail_hooks.check_command_policy(command, "feat/test")
    assert reason is not None


@pytest.mark.parametrize(
    "command",
    [
        "git push origin feat/test",
        "git push -n origin feat/test",
        "git status --porcelain",
        ".venv\\Scripts\\python.exe -m pip install ruff",
        ".venv/bin/python -m pip install ruff",
        "rm -rf .pytest_cache",
        "Remove-Item dist -Recurse -Force",
    ],
)
def test_check_command_policy_allows_safe_commands(command: str) -> None:
    """Ensure normal branch pushes, dry-runs, venv pip, and cache cleanups pass."""
    reason = guardrail_hooks.check_command_policy(command, "feat/test")
    assert reason is None


def test_pre_tool_use_blocks_edits_on_protected_branch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """File-edit tools must be denied when active branch is master or develop."""
    monkeypatch.setattr(guardrail_hooks, "get_current_branch", lambda _root: "master")
    decision = guardrail_hooks.evaluate_pre_tool_use(
        {"toolName": "replace_string_in_file", "toolInput": {"filePath": "a.py"}},
        tmp_path,
    )
    assert decision is not None
    assert decision["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_pre_tool_use_blocks_edits_over_prior_dirty_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """File-edit tools must be denied if prior uncommitted dirty files remain."""
    state_path = tmp_path / guardrail_hooks.SESSION_STATE_PATH
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(
        json.dumps({"started_dirty": True, "dirty_paths": ["pyschieber/game.py"]}),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        guardrail_hooks, "get_current_branch", lambda _root: "feat/demo"
    )
    monkeypatch.setattr(
        guardrail_hooks, "get_dirty_paths", lambda _root: ["pyschieber/game.py"]
    )
    decision = guardrail_hooks.evaluate_pre_tool_use(
        {"toolName": "edit_file", "toolInput": {"Path": "pyschieber/game.py"}},
        tmp_path,
    )
    assert decision is not None
    assert decision["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_pre_push_wip_and_secret_helpers() -> None:
    """Verify WIP subject, secret path, and conflict-marker detectors."""
    assert pre_push.is_wip_subject("wip(ismcts): partial tree fix")
    assert pre_push.is_wip_subject("WIP: handoff")
    assert not pre_push.is_wip_subject("feat: add guardrail hooks")

    assert pre_push.is_forbidden_secret_path(".env")
    assert pre_push.is_forbidden_secret_path("config/prod.pem")
    assert not pre_push.is_forbidden_secret_path(".env.example")

    assert pre_push.has_conflict_markers("<<<<<<< HEAD\nx\n=======\ny\n>>>>>>> b\n")
    assert not pre_push.has_conflict_markers("clean python code")


def test_pre_push_blocks_wip_commits_to_master(tmp_path: Path) -> None:
    """Ensure check_pushed_commits rejects wip: commits targeting master."""
    subprocess.run(["git", "init", "-b", "master"], cwd=tmp_path, check=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"], cwd=tmp_path, check=True
    )
    subprocess.run(["git", "config", "user.name", "Test"], cwd=tmp_path, check=True)

    sample = tmp_path / "sample.py"
    sample.write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "add", "sample.py"], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-m", "wip: handoff"], cwd=tmp_path, check=True)
    sha = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()

    updates = pre_push.parse_push_stdin(
        f"refs/heads/master {sha} refs/heads/master {pre_push.ZERO_SHA}\n"
    )
    errors = pre_push.check_pushed_commits(updates, tmp_path)
    assert any("wip: handoff" in err for err in errors)


def test_pre_push_handles_non_ascii_filenames(tmp_path: Path) -> None:
    """Ensure NUL-delimited path listing handles umlauts without quotePath escaping."""
    subprocess.run(["git", "init", "-b", "master"], cwd=tmp_path, check=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"], cwd=tmp_path, check=True
    )
    subprocess.run(["git", "config", "user.name", "Test"], cwd=tmp_path, check=True)

    doc = tmp_path / "Röntgenareal.md"
    doc.write_text("# Clean\n", encoding="utf-8")
    subprocess.run(["git", "add", "Röntgenareal.md"], cwd=tmp_path, check=True)
    subprocess.run(
        ["git", "commit", "-m", "docs: add umlaut file"], cwd=tmp_path, check=True
    )
    sha = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()

    updates = pre_push.parse_push_stdin(
        f"refs/heads/feat/test {sha} refs/heads/feat/test {pre_push.ZERO_SHA}\n"
    )
    errors = pre_push.check_pushed_commits(updates, tmp_path)
    assert errors == []
