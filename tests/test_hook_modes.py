"""Die Hook-Einstiege muessen im Git-Index ausfuehrbar sein (100755)."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOKS = (".githooks/pre-commit", ".githooks/commit-msg", ".githooks/pre-push")


def test_hook_entrypoints_are_executable_in_index() -> None:
    result = subprocess.run(  # noqa: S603
        ["git", "-C", str(ROOT), "ls-files", "-s", *HOOKS],  # noqa: S607
        capture_output=True,
        check=True,
        text=True,
        encoding="utf-8",
    )
    modes = {line.split(None, 3)[3]: line.split()[0] for line in result.stdout.splitlines() if line.strip()}
    assert modes == {hook: "100755" for hook in HOOKS}
