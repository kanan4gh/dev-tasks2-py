"""Files that agent tools write into the working tree must stay out of git.

The playwright MCP server saves screenshots and snapshots under `.playwright-mcp/` in the
working tree by default (GitHub issue #92, item 4). The check goes through
`git check-ignore`, as in `test_worktree_scan_exclusion.py`.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).parents[2]

IGNORED_PATHS = (
    ".playwright-mcp/",
    ".playwright-mcp/page-2026-01-01T00-00-00-000Z.png",
    ".claude/settings.local.json",
    ".claude/hooks/state/session.json",
    ".claude/worktrees/fixture/AGENTS.md",
    "src/example/__pycache__/app.cpython-312.pyc",
)
# 過剰無視の検出用
TRACKED_PATHS = (
    ".claude/.gitignore",
    ".claude/settings.json",
    ".claude/hooks/remind_tasklist_update.py",
    ".mcp.json.example",
)


def is_ignored(relative_path: str) -> bool:
    """git のignore解決で無視対象かを返す(index を参照しない)。"""
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", "-q", "--", relative_path],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    if result.returncode not in (0, 1):
        raise AssertionError(
            f"git check-ignore failed for {relative_path}: {result.stderr.decode(errors='replace')}"
        )
    return result.returncode == 0


def test_generated_files_are_ignored() -> None:
    for path in IGNORED_PATHS:
        assert is_ignored(path), f"{path} が無視対象になっていない"


def test_managed_files_are_not_ignored() -> None:
    for path in TRACKED_PATHS:
        assert not is_ignored(path), f"{path} が誤って無視されている"
