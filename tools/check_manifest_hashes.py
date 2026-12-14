#!/usr/bin/env python3
"""Prueft die SHA-256-Tabelle im PROJECT_MANIFEST.md gegen die Dateien im Projekt.

Aufruf:
    python tools/check_manifest_hashes.py            # nur pruefen (Exitcode 1 bei Abweichung)
    python tools/check_manifest_hashes.py --update   # Hashes der Tabelle aktualisieren

Der Vergleich nutzt die Pfade aus der Artefakt-Tabelle des Manifests. Absolute Pfade
(aktive Automationsdateien der Codex-App) werden gegen das Dateisystem geprueft, relative
Pfade gegen den Projektordner.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "PROJECT_MANIFEST.md"
ROW_RE = re.compile(
    r"^\|(?P<pre>[ \t]*)`(?P<rel>[^`]+)`(?P<gap1>[ \t]*)\|"
    r"(?P<gap2>[ \t]*)`(?P<hash>[0-9A-F]{64})`(?P<post>[ \t]*)\|$",
    re.M,
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def resolve(rel: str) -> Path:
    # Windows-Pfad mit Laufwerksbuchstabe oder UNC
    if len(rel) > 2 and rel[1] == ":" or rel.startswith("\\\\"):
        return Path(rel)
    return ROOT / rel


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--update", action="store_true", help="Hashes in der Manifest-Tabelle aktualisieren")
    args = parser.parse_args()

    if not MANIFEST.exists():
        print(f"FEHLER: Manifest nicht gefunden: {MANIFEST}", file=sys.stderr)
        return 2

    text = MANIFEST.read_text(encoding="utf-8")
    rows = list(ROW_RE.finditer(text))
    if not rows:
        print("FEHLER: keine Artefakt-Tabelle im Manifest gefunden.", file=sys.stderr)
        return 2

    problems: list[tuple[str, str]] = []
    for match in rows:
        rel = match.group("rel")
        expected = match.group("hash")
        path = resolve(rel)
        if not path.exists():
            problems.append((rel, "FEHLT"))
            continue
        actual = sha256(path)
        if actual != expected:
            problems.append((rel, "HASH-ABWEICHUNG"))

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

        updated = ROW_RE.sub(replace, text)
        MANIFEST.write_text(updated, encoding="utf-8", newline="\n")
        print(f"Manifest aktualisiert: {len(rows)} Eintraege neu gehasht.")
        return 0

    if problems:
        print(f"Pruefnachweis abweichend: {len(problems)} von {len(rows)} Eintraegen")
        for rel, kind in problems:
            print(f"  {kind}: {rel}")
        return 1

    print(f"Pruefnachweis bestanden: {len(rows)} Artefakte, alle Hashes aktuell.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
