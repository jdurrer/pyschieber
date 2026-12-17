"""Pre-push verification gate for PySchieber milestones and protected branches."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

PROTECTED_BRANCHES = frozenset({"master", "develop"})
ZERO_SHA = "0" * 40
WIP_SUBJECT_RE = re.compile(r"^wip(?:\([^)]*\))?(?::|\s|$)", re.IGNORECASE)
CONFLICT_MARKER_RE = re.compile(r"^(<{7} |={7}$|>{7} )", re.MULTILINE)
SECRET_FILENAME_RE = re.compile(
    r"(?:^|/)(?:\.env(?:\.[^/]+)?|id_rsa|id_ed25519|.*\.pem|.*\.key)$",
    re.IGNORECASE,
)
ALLOWED_ENV_SUFFIXES = (".example", ".template", ".sample")
MAX_ADDED_BLOB_BYTES = 5 * 1024 * 1024


@dataclass(frozen=True)
class PushRefUpdate:
    """One ref update line received on pre-push stdin."""

    local_ref: str
    local_sha: str
    remote_ref: str
    remote_sha: str

    @property
    def target_branch(self) -> str | None:
        """Return branch name if ``remote_ref`` targets ``refs/heads/*``."""
        prefix = "refs/heads/"
        if self.remote_ref.startswith(prefix):
            return self.remote_ref[len(prefix) :]
        return None


def parse_push_stdin(stdin_text: str) -> list[PushRefUpdate]:
    """Parse ``git push`` ref update lines from standard input."""
    updates: list[PushRefUpdate] = []
    for raw_line in stdin_text.splitlines():
        parts = raw_line.strip().split()
        if len(parts) != 4:
            continue
        updates.append(
            PushRefUpdate(
                local_ref=parts[0],
                local_sha=parts[1],
                remote_ref=parts[2],
                remote_sha=parts[3],
            )
        )
    return updates


def is_wip_subject(subject: str) -> bool:
    """Return True when a commit subject marks an incomplete WIP checkpoint."""
    return bool(WIP_SUBJECT_RE.match(subject.strip()))


def is_forbidden_secret_path(rel_path: str) -> bool:
    """Return True when a tracked path looks like an environment secret or key."""
    normalized = rel_path.replace("\\", "/")
    if not SECRET_FILENAME_RE.match(normalized):
        return False
    return not normalized.lower().endswith(ALLOWED_ENV_SUFFIXES)


def has_conflict_markers(text: str) -> bool:
    """Return True when text contains unresolved git merge-conflict markers."""
    return bool(CONFLICT_MARKER_RE.search(text))


def _clean_git_env() -> dict[str, str]:
    """Return environment without hook-injected ``GIT_*`` repo overrides."""
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def _git_output(args: list[str], cwd: Path) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=cwd,
        env=_clean_git_env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return result.stdout


def _resolve_rev_range(update: PushRefUpdate, repo_root: Path) -> str:
    """Resolve the commit range represented by ``update``."""
    if update.remote_sha != ZERO_SHA:
        return f"{update.remote_sha}..{update.local_sha}"
    candidates = [
        ref
        for ref in ("origin/master", "master", "origin/main", "main")
        if ref != update.target_branch
    ]
    env = _clean_git_env()
    for base_ref in candidates:
        merge_base = subprocess.run(
            ["git", "merge-base", base_ref, update.local_sha],
            cwd=repo_root,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        base = merge_base.stdout.strip()
        if merge_base.returncode == 0 and base and base != update.local_sha:
            return f"{base}..{update.local_sha}"
    return update.local_sha


def _list_changed_files(rev_range: str, local_sha: str, repo_root: Path) -> list[str]:
    """List NUL-delimited UTF-8 file paths changed in ``rev_range``."""
    if ".." in rev_range:
        cmd = ["diff", "-z", "--name-only", "--diff-filter=AM", rev_range]
    else:
        cmd = ["ls-tree", "-r", "-z", "--name-only", local_sha]
    raw = _git_output(cmd, repo_root)
    return [entry for entry in raw.split("\0") if entry]


def check_pushed_commits(updates: list[PushRefUpdate], repo_root: Path) -> list[str]:
    """Validate commit subjects, secret paths, blob sizes, and conflict markers."""
    errors: list[str] = []
    for update in updates:
        if update.local_sha == ZERO_SHA:
            continue
        rev_range = _resolve_rev_range(update, repo_root)
        branch = update.target_branch

        if branch in PROTECTED_BRANCHES:
            subjects = _git_output(
                ["log", "--format=%s", rev_range], repo_root
            ).splitlines()
            wip_commits = [s for s in subjects if is_wip_subject(s)]
            if wip_commits:
                errors.append(
                    f"Blocked push to protected branch '{branch}': "
                    f"found WIP checkpoint commit(s): {wip_commits[0]!r}"
                )

        changed_files = _list_changed_files(rev_range, update.local_sha, repo_root)
        for rel_path in changed_files:
            if is_forbidden_secret_path(rel_path):
                errors.append(f"Blocked secret-like file in push: {rel_path}")
                continue

            blob_spec = f"{update.local_sha}:{rel_path}"
            size_raw = _git_output(["cat-file", "-s", blob_spec], repo_root).strip()
            if int(size_raw) > MAX_ADDED_BLOB_BYTES and ".." in rev_range:
                errors.append(
                    f"Blocked oversized file (>5 MB) in push: {rel_path} ({size_raw} bytes)"
                )
                continue

            if rel_path.endswith((".py", ".md", ".yml", ".yaml", ".json", ".toml")):
                content = _git_output(["cat-file", "-p", blob_spec], repo_root)
                if has_conflict_markers(content):
                    errors.append(f"Unresolved conflict markers in {rel_path}")

    return errors


def collect_changed_python_files(
    updates: list[PushRefUpdate], repo_root: Path
) -> list[str]:
    """Return existing Python files touched in the pushed commits."""
    changed: set[str] = set()
    for update in updates:
        if update.local_sha == ZERO_SHA:
            continue
        rev_range = _resolve_rev_range(update, repo_root)
        for rel_path in _list_changed_files(rev_range, update.local_sha, repo_root):
            if rel_path.endswith(".py") and (repo_root / rel_path).is_file():
                changed.add(rel_path)
    return sorted(changed)


def build_milestone_commands(
    python_executable: str, changed_py_files: list[str]
) -> list[tuple[str, list[str]]]:
    """Return the ordered list of milestone verification commands."""
    commands: list[tuple[str, list[str]]] = []
    if changed_py_files:
        commands.extend(
            [
                (
                    "Ruff format check (changed Python files)",
                    [
                        python_executable,
                        "-m",
                        "ruff",
                        "format",
                        "--check",
                        *changed_py_files,
                    ],
                ),
                (
                    "Ruff lint check (changed Python files)",
                    [python_executable, "-m", "ruff", "check", *changed_py_files],
                ),
                (
                    "Mypy type check (changed Python files)",
                    [
                        python_executable,
                        "-m",
                        "mypy",
                        "--follow-imports=silent",
                        *changed_py_files,
                    ],
                ),
            ]
        )
    commands.extend(
        [
            (
                "Spoke INDEX.md sync",
                [python_executable, ".github/hooks/check_area_indexes.py", "--check"],
            ),
            (
                "Knowledge INDEX.md sync",
                [
                    python_executable,
                    ".github/hooks/check_knowledge_index.py",
                    "--check",
                ],
            ),
            (
                "Full pytest suite (--no-testmon)",
                [python_executable, "-m", "pytest", "--no-testmon", "-q"],
            ),
        ]
    )
    return commands


def run_milestone_checks(
    repo_root: Path, python_executable: str, changed_py_files: list[str]
) -> int:
    """Run all milestone checks with ``PYTHONPATH`` pinned to ``repo_root``."""
    env = _clean_git_env()
    existing_pythonpath = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = (
        f"{repo_root}{os.pathsep}{existing_pythonpath}"
        if existing_pythonpath
        else str(repo_root)
    )

    for label, command in build_milestone_commands(python_executable, changed_py_files):
        print(f"[pre-push] Running {label}...")
        result = subprocess.run(command, cwd=repo_root, env=env, check=False)
        if result.returncode != 0:
            print(
                f"[pre-push] FAILED: {label} (exit {result.returncode})",
                file=sys.stderr,
            )
            return result.returncode
    return 0


def main() -> int:
    """Validate incoming pre-push ref updates and run full milestone checks."""
    repo_root = Path(_git_output(["rev-parse", "--show-toplevel"], Path.cwd()).strip())
    stdin_text = "" if sys.stdin.isatty() else sys.stdin.read()
    updates = parse_push_stdin(stdin_text)

    if updates and all(u.local_sha == ZERO_SHA for u in updates):
        print("[pre-push] Branch deletion push — skipping code checks.")
        return 0

    commit_errors = check_pushed_commits(updates, repo_root)
    if commit_errors:
        for err in commit_errors:
            print(f"[pre-push] ERROR: {err}", file=sys.stderr)
        return 1

    changed_py_files = collect_changed_python_files(updates, repo_root)
    status = run_milestone_checks(repo_root, sys.executable, changed_py_files)
    if status == 0:
        print("[pre-push] All milestone checks passed.")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
