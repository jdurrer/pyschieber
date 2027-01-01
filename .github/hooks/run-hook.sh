#!/usr/bin/env sh
# Cross-worktree hook runner for Copilot hooks on POSIX systems.

set -eu

SCRIPT_PATH="$1"
shift

REPO_ROOT="$(git rev-parse --show-toplevel)"
COMMON_GIT_DIR="$(git rev-parse --git-common-dir)"

case "$COMMON_GIT_DIR" in
    /*|[A-Za-z]:*) ;;
    *) COMMON_GIT_DIR="$REPO_ROOT/$COMMON_GIT_DIR" ;;
esac
MAIN_ROOT="$(cd "$COMMON_GIT_DIR/.." && pwd)"

PYTHON_BIN=""
for candidate in \
    "$REPO_ROOT/.venv/bin/python" \
    "$MAIN_ROOT/.venv/bin/python" \
    "$REPO_ROOT/.venv/Scripts/python.exe" \
    "$MAIN_ROOT/.venv/Scripts/python.exe"
do
    if [ -x "$candidate" ]; then
        PYTHON_BIN="$candidate"
        break
    fi
done

if [ -z "$PYTHON_BIN" ]; then
    echo "No .venv Python interpreter found in $REPO_ROOT or $MAIN_ROOT." >&2
    exit 1
fi

export PYTHONPATH="${REPO_ROOT}${PYTHONPATH:+:$PYTHONPATH}"
exec "$PYTHON_BIN" "$REPO_ROOT/$SCRIPT_PATH" "$@"
