"""Tests fuer den formatierungstoleranten Hash-Pruefer des PROJECT_MANIFEST.md."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import check_manifest_hashes as manifest  # noqa: E402

ARTEFACT = "artefakt.txt"


def _git(repo: Path, *args: str) -> None:
    subprocess.run(  # noqa: S603
        ["git", "-C", str(repo), *args],  # noqa: S607
        check=True,
        capture_output=True,
    )


def _prepare(tmp_path: Path) -> Path:
    """Testdatei anlegen und den Pfad des noch leeren Manifests liefern."""
    (tmp_path / ARTEFACT).write_bytes(b"inhalt\n")
    return tmp_path / "PROJECT_MANIFEST.md"


def _write_manifest(target: Path, rows: list[str]) -> None:
    target.write_text(
        "| Datei | SHA-256 |\n| --- | --- |\n" + "\n".join(rows) + "\n",
        encoding="utf-8",
    )


def _run(
    target: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], *args: str
) -> tuple[int, str]:
    monkeypatch.setattr(manifest, "ROOT", target.parent)
    monkeypatch.setattr(manifest, "MANIFEST", target)
    monkeypatch.setattr(sys, "argv", ["check_manifest_hashes.py", *args])
    code = manifest.main()
    return code, capsys.readouterr().out


def test_padded_and_compact_rows_are_both_checked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = _prepare(tmp_path)
    digest = manifest.sha256(tmp_path / ARTEFACT)
    _write_manifest(target, [f"| `{ARTEFACT}` | `{digest}` |", f"|`{ARTEFACT}`|`{digest}`|"])
    assert len(manifest.ROW_RE.findall(target.read_text(encoding="utf-8"))) == 2
    code, out = _run(target, monkeypatch, capsys)
    assert code == 0, out
    assert "2 Artefakte" in out


def test_mismatch_and_missing_file_are_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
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


def test_malformed_hash_row_is_reported_in_worktree_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = _prepare(tmp_path)
    digest = manifest.sha256(tmp_path / ARTEFACT)
    _write_manifest(target, [f"| `{ARTEFACT}` | `{digest[:-1]}z` |"])
    code, out = _run(target, monkeypatch, capsys)
    assert code == 1
    assert f"ZEILE UNGUELTIG: {ARTEFACT}" in out


def test_malformed_hash_row_is_reported_in_staged_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = _prepare(tmp_path)
    digest = manifest.sha256(tmp_path / ARTEFACT)
    _write_manifest(target, [f"| `{ARTEFACT}` | `{digest[:-1]}z` |"])
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", ARTEFACT, "PROJECT_MANIFEST.md")
    code, out = _run(target, monkeypatch, capsys, "--staged")
    assert code == 1
    assert f"ZEILE UNGUELTIG: {ARTEFACT}" in out


def test_damaged_hash_table_header_is_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = _prepare(tmp_path)
    digest = manifest.sha256(tmp_path / ARTEFACT)
    target.write_text(
        f"| Datei | SHA-25 |\n| --- | --- |\n| `{ARTEFACT}` | `{digest}` |\n",
        encoding="utf-8",
    )
    code, out = _run(target, monkeypatch, capsys)
    assert code == 1
    assert "TABELLE UNGUELTIG: Zeile 1" in out


def test_bare_row_without_leading_pipe_is_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = _prepare(tmp_path)
    digest = manifest.sha256(tmp_path / ARTEFACT)
    target.write_text(
        f"| Datei | SHA-256 |\n| --- | --- |\n| `{ARTEFACT}` | `{digest}` |\n`{ARTEFACT}` | `{digest}` |\n",
        encoding="utf-8",
    )
    code, out = _run(target, monkeypatch, capsys)
    assert code == 1
    assert "TABELLE UNGUELTIG: Zeile 4" in out


def test_update_rewrites_hashes_and_preserves_cell_padding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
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


def test_resolve_backslash_relative_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(manifest, "ROOT", tmp_path)
    target = tmp_path / "analysis" / "openrouter_token_profile.py"
    target.parent.mkdir(parents=True)
    target.write_bytes(b"x\n")
    resolved = manifest.resolve(r"analysis\openrouter_token_profile.py")
    assert resolved == target
    assert resolved.exists()


def test_staged_mode_uses_the_index_not_the_working_tree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = _prepare(tmp_path)
    digest = manifest.sha256(tmp_path / ARTEFACT)
    _write_manifest(target, [f"| `{ARTEFACT}` | `{digest}` |"])
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", ARTEFACT, "PROJECT_MANIFEST.md")
    (tmp_path / ARTEFACT).write_bytes(b"nur im Arbeitsbaum geaendert\n")
    code, out = _run(target, monkeypatch, capsys, "--staged")
    assert code == 0, out
    assert "Git-Index" in out


def test_staged_mode_blocks_partial_staging(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = _prepare(tmp_path)
    old_digest = manifest.sha256(tmp_path / ARTEFACT)
    _write_manifest(target, [f"| `{ARTEFACT}` | `{old_digest}` |"])
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", ARTEFACT, "PROJECT_MANIFEST.md")
    # Artefakt und Manifest aendern, aber nur das Manifest stagen.
    (tmp_path / ARTEFACT).write_bytes(b"neu\n")
    new_digest = manifest.sha256(tmp_path / ARTEFACT)
    _write_manifest(target, [f"| `{ARTEFACT}` | `{new_digest}` |"])
    _git(tmp_path, "add", "PROJECT_MANIFEST.md")
    code, out = _run(target, monkeypatch, capsys)
    assert code == 0, out
    code, out = _run(target, monkeypatch, capsys, "--staged")
    assert code == 1
    assert f"HASH-ABWEICHUNG: {ARTEFACT}" in out


def test_update_and_staged_cannot_be_combined(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = _prepare(tmp_path)
    _write_manifest(target, [f"| `{ARTEFACT}` | `{'0' * 64}` |"])
    code, _ = _run(target, monkeypatch, capsys, "--update", "--staged")
    assert code == 2
