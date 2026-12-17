"""Fail when a tracked text file contains CR line endings or a UTF-8 BOM.

`.gitattributes` pins LF and `.editorconfig` makes editors write LF, but both
are declarations, not proof: a tool that rewrites a file with CRLF, a file with
CR-only endings, or an editor that saves with a BOM, gets past them. This check
is the proof and runs in CI, so the working copy cannot drift file by file.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

# Mirrors the binary exceptions in .gitattributes; extend both lists together.
BINARY_SUFFIXES = frozenset(
    {".png", ".jpg", ".jpeg", ".gif", ".ico", ".gguf", ".woff", ".woff2", ".pdf", ".xlsx", ".ods", ".lnk"}
)
BOM = b"\xef\xbb\xbf"


def tracked_files() -> list[Path]:
    """Return the paths of all files tracked by Git in this repository."""
    result = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True)  # noqa: S603, S607
    return [Path(name) for name in result.stdout.decode("utf-8").split("\0") if name]


def main() -> int:
    problems: list[str] = []
    for path in tracked_files():
        if path.suffix.lower() in BINARY_SUFFIXES or not path.is_file():
            continue
        data = path.read_bytes()
        if b"\0" in data:
            # Binary content without a listed suffix; git treats it the same way.
            continue
        if data.startswith(BOM):
            problems.append(f"{path}: UTF-8 BOM")
        if b"\r\n" in data:
            problems.append(f"{path}: CRLF line ending")
        elif b"\r" in data:
            problems.append(f"{path}: CR-only line ending")
    for problem in problems:
        print(problem)
    if problems:
        print(f"{len(problems)} problem(s): text files must use LF and UTF-8 without BOM.")
        return 1
    print("Line endings and encoding OK.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
