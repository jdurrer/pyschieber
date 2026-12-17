"""Actively reconcile or verify the repository's spoke INDEX.md files against disk.

Intended to run as a Copilot sessionStart hook from `.github/hooks/hooks.json`,
and in read-only ``--check`` mode from `.githooks/pre-push` and CI.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

INDEX_FILENAME = "INDEX.md"
IGNORED_FILENAMES = {INDEX_FILENAME, "CLAUDE.md"}
IGNORED_DIR_NAMES = {
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    ".venv",
    ".venv-build",
    "build",
    "dist",
    "venv",
}
PLACEHOLDER_DESCRIPTION = "_(needs a description)_"
PATH_COLUMN = "File Path"


@dataclass(frozen=True)
class AreaConfig:
    """One spoke's reconciliation rules."""

    columns: tuple[str, ...]
    build_row: Callable[[str, Path, dict[str, str] | None], dict[str, str]]


def find_owned_files(area_dir: Path) -> set[str]:
    """List files ``area_dir``'s own ``INDEX.md`` is responsible for."""
    owned: set[str] = set()

    def _walk(current_dir: Path) -> None:
        for entry in current_dir.iterdir():
            if entry.is_dir():
                if entry.name in IGNORED_DIR_NAMES or entry.name.endswith(".egg-info"):
                    continue
                if (entry / INDEX_FILENAME).exists():
                    continue
                _walk(entry)
            elif entry.is_file() and entry.name not in IGNORED_FILENAMES:
                owned.add(entry.relative_to(area_dir).as_posix())

    _walk(area_dir)
    return owned


def parse_index_table(
    index_path: Path, columns: tuple[str, ...]
) -> dict[str, dict[str, str]]:
    """Parse an area ``INDEX.md``'s data rows, keyed by path."""
    if not index_path.exists():
        return {}

    rows: dict[str, dict[str, str]] = {}
    for line in index_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue

        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if len(cells) != len(columns):
            continue

        path = cells[0].strip("`")
        if not path or path.lower() == columns[0].lower():
            continue
        if set(path) <= {"-"}:
            continue

        rows[path] = dict(zip(columns, [path, *cells[1:]], strict=True))
    return rows


def build_table_block(columns: tuple[str, ...], rows: dict[str, dict[str, str]]) -> str:
    """Render an area's table: header, separator, and one row per path, sorted."""
    lines = [
        "| " + " | ".join(columns) + " |",
        "|" + "|".join(["---"] * len(columns)) + "|",
    ]
    for path in sorted(rows):
        row = rows[path]
        cells = [
            f"`{path}`" if col == PATH_COLUMN else row.get(col, "") for col in columns
        ]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def rewrite_index_table(
    index_path: Path, columns: tuple[str, ...], rows: dict[str, dict[str, str]]
) -> None:
    """Replace an area ``INDEX.md``'s table in place, preserving surrounding text."""
    text = index_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    header_line = "| " + " | ".join(columns) + " |"

    try:
        header_idx = lines.index(header_line)
    except ValueError as exc:
        raise ValueError(
            f"Could not locate the expected table header in {index_path}: {header_line!r}"
        ) from exc

    table_end = header_idx + 2
    while table_end < len(lines) and lines[table_end].strip().startswith("|"):
        table_end += 1

    new_lines = [
        *lines[:header_idx],
        *build_table_block(columns, rows).splitlines(),
        *lines[table_end:],
    ]
    new_text = "\n".join(new_lines) + ("\n" if text.endswith("\n") else "")
    index_path.write_text(new_text, encoding="utf-8")


def _preserve_or_default(
    previous: dict[str, str] | None, key: str, default: str
) -> str:
    """Keep an existing, already-replaced value; otherwise use ``default``."""
    if previous is not None:
        existing = previous.get(key)
        if existing and existing != PLACEHOLDER_DESCRIPTION:
            return existing
    return default


def _describe_python_module(full_path: Path) -> str | None:
    """Extract the first line of a Python module's docstring, or None."""
    try:
        tree = ast.parse(full_path.read_text(encoding="utf-8"))
        docstring = ast.get_docstring(tree)
    except (SyntaxError, UnicodeDecodeError, OSError):
        return None

    if not docstring:
        return None
    return docstring.strip().splitlines()[0].strip()


def _python_row(
    rel_path: str, full_path: Path, _previous: dict[str, str] | None
) -> dict[str, str]:
    """Row builder for code-directory spokes."""
    description = _describe_python_module(full_path) or "No module docstring."
    return {PATH_COLUMN: rel_path, "Description": description}


def _mixed_code_row(
    rel_path: str, full_path: Path, previous: dict[str, str] | None
) -> dict[str, str]:
    """Build a row for a code spoke containing Python and other files."""
    if full_path.suffix == ".py":
        return _python_row(rel_path, full_path, previous)
    return _docs_row(rel_path, full_path, previous)


def _docs_row(
    rel_path: str, full_path: Path, previous: dict[str, str] | None
) -> dict[str, str]:
    """Row builder for ``docs/``: preserve descriptions or add placeholder."""
    default = (
        "Placeholder (empty)."
        if full_path.stat().st_size == 0
        else PLACEHOLDER_DESCRIPTION
    )
    return {
        PATH_COLUMN: rel_path,
        "Description": _preserve_or_default(previous, "Description", default),
    }


def _benchmark_row(
    rel_path: str, full_path: Path, previous: dict[str, str] | None
) -> dict[str, str]:
    """Row builder for ``benchmark/`` preserving its 4-column schema."""
    default_type = "Documentation" if full_path.suffix == ".md" else "Module"
    if full_path.suffix == ".py":
        docstring = _describe_python_module(full_path)
        default_desc = (
            "Placeholder (empty)."
            if full_path.stat().st_size == 0 and not docstring
            else (docstring or PLACEHOLDER_DESCRIPTION)
        )
        description = (
            docstring
            if docstring
            else _preserve_or_default(previous, "Description", default_desc)
        )
    else:
        description = _preserve_or_default(
            previous, "Description", PLACEHOLDER_DESCRIPTION
        )

    return {
        PATH_COLUMN: rel_path,
        "Type": _preserve_or_default(previous, "Type", default_type),
        "Status": _preserve_or_default(previous, "Status", "Active"),
        "Description": description,
    }


def build_area_configs(workspace_root: Path) -> dict[str, AreaConfig]:
    """Build the reconciliation config for every spoke this hook covers."""
    del workspace_root
    python_columns = (PATH_COLUMN, "Description")
    benchmark_columns = (PATH_COLUMN, "Type", "Status", "Description")

    return {
        "benchmark": AreaConfig(columns=benchmark_columns, build_row=_benchmark_row),
        "docs": AreaConfig(columns=python_columns, build_row=_docs_row),
        "pyschieber": AreaConfig(columns=python_columns, build_row=_mixed_code_row),
        "tests": AreaConfig(columns=python_columns, build_row=_mixed_code_row),
    }


def reconcile_area(
    area_dir: Path, area_name: str, config: AreaConfig, *, check_only: bool = False
) -> tuple[bool, list[str]]:
    """Reconcile or verify one area's ``INDEX.md`` against disk."""
    owned = find_owned_files(area_dir)
    index_path = area_dir / INDEX_FILENAME
    existing_rows = parse_index_table(index_path, config.columns)

    new_rows = {
        rel_path: config.build_row(
            rel_path, area_dir / rel_path, existing_rows.get(rel_path)
        )
        for rel_path in owned
    }

    changed = new_rows != existing_rows
    if changed and not check_only:
        rewrite_index_table(index_path, config.columns, new_rows)

    needs_description = sorted(
        f"{area_name}/{rel_path}"
        for rel_path, row in new_rows.items()
        if row.get("Description") == PLACEHOLDER_DESCRIPTION
    )
    return changed, needs_description


def build_report(needs_description: list[str]) -> str:
    """Format the residual 'needs a real description' list as ``additionalContext``."""
    if not needs_description:
        return ""

    lines = ["Spoke INDEX.md rows were auto-added but still need a real description:"]
    lines.extend(f"  - {path}" for path in needs_description)
    lines.append(
        f'Replace the "{PLACEHOLDER_DESCRIPTION}" placeholder with real text once you '
        "know what the file is; everything else in these rows is kept in sync automatically."
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Reconcile or verify every configured spoke ``INDEX.md`` against disk."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify index sync without modifying files; exit non-zero on drift.",
    )
    args = parser.parse_args(argv)

    workspace_root = Path.cwd()
    configs = build_area_configs(workspace_root)

    out_of_sync: list[str] = []
    needs_description: list[str] = []
    for area_name, config in configs.items():
        area_dir = workspace_root / area_name
        if not area_dir.is_dir():
            continue
        changed, missing_desc = reconcile_area(
            area_dir, area_name, config, check_only=args.check
        )
        if changed:
            out_of_sync.append(f"{area_name}/{INDEX_FILENAME}")
        needs_description.extend(missing_desc)

    if args.check:
        if out_of_sync or needs_description:
            for index_rel in out_of_sync:
                print(
                    f"INDEX out of sync: {index_rel} "
                    "(run check_area_indexes.py to update)",
                    file=sys.stderr,
                )
            for path in sorted(needs_description):
                print(
                    f"INDEX placeholder needs description: {path}",
                    file=sys.stderr,
                )
            return 1
        return 0

    if report := build_report(sorted(needs_description)):
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "SessionStart",
                        "additionalContext": report,
                    }
                }
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
