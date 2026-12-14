"""Tests fuer den formatierungstoleranten Hash-Pruefer des PROJECT_MANIFEST.md."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import check_manifest_hashes as manifest  # noqa: E402

ARTEFACT = "artefakt.txt"


def _prepare(tmp_path: Path) -> Path:
    """Testdatei anlegen und den Pfad des noch leeren Manifests liefern."""
    (tmp_path / ARTEFACT).write_bytes(b"inhalt\n")
    return tmp_path / "PROJECT_MANIFEST.md"


def _write_manifest(target: Path, rows: list[str]) -> None:
    target.write_text(
        "| Datei | SHA-256 |\n| --- | --- |\n" + "\n".join(rows) + "\n",
        encoding="utf-8",
    )


def _run(target: Path, monkeypatch: object, capsys: object, *args: str) -> tuple[int, str]:
    monkeypatch.setattr(manifest, "ROOT", target.parent)  # type: ignore[attr-defined]
    monkeypatch.setattr(manifest, "MANIFEST", target)  # type: ignore[attr-defined]
    monkeypatch.setattr(sys, "argv", ["check_manifest_hashes.py", *args])  # type: ignore[attr-defined]
    code = manifest.main()
    return code, capsys.readouterr().out  # type: ignore[attr-defined]


def test_padded_and_compact_rows_are_both_checked(tmp_path: Path, monkeypatch: object, capsys: object) -> None:
    target = _prepare(tmp_path)
    digest = manifest.sha256(tmp_path / ARTEFACT)
    _write_manifest(target, [f"| `{ARTEFACT}` | `{digest}` |", f"|`{ARTEFACT}`|`{digest}`|"])
    assert len(manifest.ROW_RE.findall(target.read_text(encoding="utf-8"))) == 2
    code, out = _run(target, monkeypatch, capsys)
    assert code == 0, out
    assert "2 Artefakte" in out


def test_mismatch_and_missing_file_are_reported(tmp_path: Path, monkeypatch: object, capsys: object) -> None:
    target = _prepare(tmp_path)
    _write_manifest(
        target,
        [
            f"| `{ARTEFACT}` | `{'0' * 64}` |",
            f"| `fehlt.txt`    | `{'1' * 64}` |",
        ],
    )
    code, out = _run(target, monkeypatch, capsys)
    assert code == 1
    assert f"HASH-ABWEICHUNG: {ARTEFACT}" in out
    assert "FEHLT: fehlt.txt" in out


def test_update_rewrites_hashes_and_preserves_cell_padding(tmp_path: Path, monkeypatch: object, capsys: object) -> None:
    target = _prepare(tmp_path)
    padded = "| `artefakt.txt`                                                       |"
    _write_manifest(target, [f"{padded} `{'0' * 64}` |", f"|`{ARTEFACT}`|`{'0' * 64}`|"])
    before = target.read_text(encoding="utf-8").splitlines()
    code, out = _run(target, monkeypatch, capsys, "--update")
    assert code == 0, out
    actual = manifest.sha256(tmp_path / ARTEFACT)
    after = target.read_text(encoding="utf-8").splitlines()
    assert len(after) == len(before)
    assert after == [line.replace("0" * 64, actual) for line in before]
    assert after != before
