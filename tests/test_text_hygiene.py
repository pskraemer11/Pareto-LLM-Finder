"""Tests for the LF/no-BOM text hygiene check."""

from __future__ import annotations

from pathlib import Path

import check_text_hygiene as hygiene
import pytest


def test_cr_only_crlf_and_bom_are_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    cr_only = tmp_path / "cr_only.txt"
    cr_only.write_bytes(b"first\rsecond\r")
    crlf = tmp_path / "crlf.txt"
    crlf.write_bytes(b"first\r\nsecond\r\n")
    bom = tmp_path / "bom.txt"
    bom.write_bytes(b"\xef\xbb\xbffirst\n")
    clean = tmp_path / "clean.txt"
    clean.write_bytes(b"first\nsecond\n")
    monkeypatch.setattr(hygiene, "tracked_files", lambda: [clean, cr_only, crlf, bom])

    assert hygiene.main() == 1
    out = capsys.readouterr().out
    assert "cr_only.txt: CR-only line ending" in out
    assert "crlf.txt: CRLF line ending" in out
    assert "bom.txt: UTF-8 BOM" in out
    assert "clean.txt" not in out


def test_lf_only_text_passes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    clean = tmp_path / "clean.txt"
    clean.write_bytes(b"first\nsecond\n")
    monkeypatch.setattr(hygiene, "tracked_files", lambda: [clean])

    assert hygiene.main() == 0
    assert "Line endings and encoding OK." in capsys.readouterr().out
