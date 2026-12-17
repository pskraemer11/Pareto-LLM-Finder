from __future__ import annotations

import shutil
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest

ARTIFACT_ROOT = Path(__file__).resolve().parent / "artifacts"
ARTIFACT_ROOT.mkdir(parents=True, exist_ok=True)


@pytest.fixture
def tmp_path() -> Iterator[Path]:
    path = ARTIFACT_ROOT / f"tmp-{uuid.uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)
