#!/usr/bin/env python3
"""Prueft die SHA-256-Tabelle im PROJECT_MANIFEST.md gegen die Dateien im Projekt.

Aufruf:
    python tools/check_manifest_hashes.py            # Arbeitsbaum pruefen
    python tools/check_manifest_hashes.py --staged   # Git-Index pruefen (pre-commit)
    python tools/check_manifest_hashes.py --update   # Hashes der Tabelle aktualisieren

Der Vergleich nutzt die Pfade aus der Artefakt-Tabelle des Manifests. Absolute Pfade
(aktive Automationsdateien der Codex-App) werden gegen das Dateisystem geprueft, relative
Pfade gegen den Projektordner. Mit --staged werden Manifest und Dateien aus dem Git-Index
gelesen, damit ein teilweise gestagter Commit nicht am lokalen Gate vorbeikommt.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "PROJECT_MANIFEST.md"
MANIFEST_REL = "PROJECT_MANIFEST.md"
ROW_RE = re.compile(
    r"^\|(?P<pre>[ \t]*)`(?P<rel>[^`]+)`(?P<gap1>[ \t]*)\|"
    r"(?P<gap2>[ \t]*)`(?P<hash>[0-9A-F]{64})`(?P<post>[ \t]*)\|$",
    re.M,
)
_SEPARATOR_RE = re.compile(r"^\|[\s:|-]+\|\s*$")
_PATH_CELL_RE = re.compile(r"^\|\s*`([^`]+)`")


def _split_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _scan_hash_tables(text: str) -> tuple[list[tuple[int, str]], list[tuple[str, str]]]:
    """Return hash-table data rows and structural problems found in the manifest text.

    Hash tables are recognised by their section heading (`Pruefnachweis`) or by a
    two-column header (first cell `Artefakt`/`Datei`, second cell not `Wert`).
    Damaged headers, tables without a separator, a missing table in a Pruefnachweis
    section, and content directly after a hash table that is not blank or a heading
    (for example a data row without a leading pipe) are reported instead of silently
    skipping rows.
    """
    lines = text.splitlines()
    rows: list[tuple[int, str]] = []
    problems: list[tuple[str, str]] = []
    heading = ""
    pruef_headings: dict[str, tuple[int, bool]] = {}
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped.startswith("#"):
            heading = stripped
            if "prüfnachweis" in heading.casefold():
                pruef_headings[heading] = (i + 1, False)
            i += 1
            continue
        if not stripped.startswith("|"):
            i += 1
            continue
        header_cells = _split_cells(stripped)
        first = header_cells[0] if header_cells else ""
        second = header_cells[1] if len(header_cells) > 1 else ""
        in_pruef = "prüfnachweis" in heading.casefold()
        if in_pruef and heading in pruef_headings:
            pruef_headings[heading] = (pruef_headings[heading][0], True)
        intended_hash = in_pruef or (first in {"Artefakt", "Datei"} and second != "Wert")
        if i + 1 >= len(lines) or not _SEPARATOR_RE.match(lines[i + 1].strip()):
            problems.append((f"Zeile {i + 1}", "TABELLE UNGUELTIG"))
            i += 1
            continue
        j = i + 2
        while j < len(lines) and lines[j].strip().startswith("|"):
            j += 1
        if intended_hash:
            if len(header_cells) != 2 or second != "SHA-256":
                problems.append((f"Zeile {i + 1}", "TABELLE UNGUELTIG"))
            else:
                for k in range(i + 2, j):
                    rows.append((k + 1, lines[k].strip()))
            if j < len(lines):
                following = lines[j].strip()
                if following and not following.startswith("#"):
                    problems.append((f"Zeile {j + 1}", "TABELLE UNGUELTIG"))
        i = j
    for line_no, seen in pruef_headings.values():
        if not seen:
            problems.append((f"Zeile {line_no}", "TABELLE UNGUELTIG"))
    return rows, problems


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def _is_absolute(rel: str) -> bool:
    # Windows-Pfad mit Laufwerksbuchstabe oder UNC
    return (len(rel) > 2 and rel[1] == ":") or rel.startswith("\\\\")


def resolve(rel: str) -> Path:
    if _is_absolute(rel):
        return Path(rel)
    # Relative Manifest-Pfade mit Backslashes auch auf POSIX korrekt aufloesen.
    return ROOT / rel.replace("\\", "/")


def _staged_bytes(rel: str) -> bytes | None:
    if _is_absolute(rel):
        path = Path(rel)
        return path.read_bytes() if path.exists() else None
    posix = rel.replace("\\", "/")
    result = subprocess.run(  # noqa: S603
        ["git", "-C", str(ROOT), "cat-file", "blob", f":{posix}"],  # noqa: S607
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    return result.stdout


def _staged_manifest_text() -> str | None:
    data = _staged_bytes(MANIFEST_REL)
    if data is None:
        return None
    return data.decode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--update", action="store_true", help="Hashes in der Manifest-Tabelle aktualisieren")
    parser.add_argument("--staged", action="store_true", help="Git-Index statt Arbeitsbaum pruefen")
    args = parser.parse_args()

    if args.update and args.staged:
        print("FEHLER: --update und --staged sind nicht kombinierbar (erst --update, dann stagen).", file=sys.stderr)
        return 2

    if args.staged:
        text = _staged_manifest_text()
        if text is None:
            print("FEHLER: PROJECT_MANIFEST.md fehlt im Git-Index.", file=sys.stderr)
            return 2
    else:
        if not MANIFEST.exists():
            print(f"FEHLER: Manifest nicht gefunden: {MANIFEST}", file=sys.stderr)
            return 2
        text = MANIFEST.read_text(encoding="utf-8")

    table_rows, structure_problems = _scan_hash_tables(text)
    if not table_rows and not structure_problems:
        print("FEHLER: keine Artefakt-Tabelle im Manifest gefunden.", file=sys.stderr)
        return 2
    parsed: list[tuple[int, str, re.Match[str] | None]] = [
        (lineno, line, ROW_RE.match(line)) for lineno, line in table_rows
    ]

    if args.update:

        def replace(match: re.Match[str]) -> str:
            rel = match.group("rel")
            path = resolve(rel)
            if not path.exists():
                return match.group(0)
            # Polsterung der Zelle beibehalten, damit --update die Tabelle nicht umformatiert.
            return (
                f"|{match.group('pre')}`{rel}`{match.group('gap1')}|"
                f"{match.group('gap2')}`{sha256(path)}`{match.group('post')}|"
            )

        invalid = [entry for entry in parsed if entry[2] is None]
        if structure_problems:
            for label, kind in structure_problems:
                print(f"  {kind}: {label}")
        updated = ROW_RE.sub(replace, text)
        MANIFEST.write_text(updated, encoding="utf-8", newline="\n")
        print(f"Manifest aktualisiert: {len(parsed) - len(invalid)} Eintraege neu gehasht.")
        if invalid or structure_problems:
            print("WARNUNG: ungueltige Tabellenzeilen oder Tabellenstruktur; nicht alles aktualisiert/geprueft.")
            return 1
        return 0

    problems: list[tuple[str, str]] = list(structure_problems)
    for lineno, line, match in parsed:
        if match is None:
            path_cell = _PATH_CELL_RE.match(line)
            label = path_cell.group(1) if path_cell else f"Zeile {lineno}"
            problems.append((label, "ZEILE UNGUELTIG"))
            continue
        rel = match.group("rel")
        expected = match.group("hash")
        if args.staged:
            data = _staged_bytes(rel)
            if data is None:
                problems.append((rel, "FEHLT"))
                continue
            actual = sha256_bytes(data)
        else:
            path = resolve(rel)
            if not path.exists():
                problems.append((rel, "FEHLT"))
                continue
            actual = sha256(path)
        if actual != expected:
            problems.append((rel, "HASH-ABWEICHUNG"))

    if problems:
        print(f"Pruefnachweis abweichend: {len(problems)} Problem(e) bei {len(parsed)} Eintraegen")
        for rel, kind in problems:
            print(f"  {kind}: {rel}")
        return 1

    source = "Git-Index" if args.staged else "Arbeitsbaum"
    print(f"Pruefnachweis bestanden: {len(parsed)} Artefakte im {source}, alle Hashes aktuell.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
