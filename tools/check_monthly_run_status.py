# -*- coding: utf-8 -*-
"""Read-only status of the latest monthly run, independent of the agent harness.

The verdict is derived from the run records written by automation/start_monthly_run.ps1
and from the run entries in automation/memory.md. No Codex or OpenCode database is read.
Exit code 0 always; the caller reads the JSON verdict.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "review" / "monthly-runs"
MEMORY_FILE = ROOT / "automation" / "memory.md"
RUN_WORDS = ("Lauf", "Refresh", "Workbook", "Nachhollauf", "Vollperioden")


def local_now() -> dt.datetime:
    return dt.datetime.now().astimezone()


def expected_run_time(now: dt.datetime) -> dt.datetime:
    return now.replace(day=1, hour=14, minute=0, second=0, microsecond=0)


def memory_info(month: str) -> dict[str, Any]:
    headings: list[str] = []
    if MEMORY_FILE.exists():
        text = MEMORY_FILE.read_text(encoding="utf-8", errors="replace")
        headings = [line.strip() for line in text.splitlines() if line.startswith("## ")]
    entries = [h for h in headings if month in h and any(word in h for word in RUN_WORDS)]
    return {
        "file_present": MEMORY_FILE.exists(),
        "has_entry_for_month": bool(entries),
        "run_entries_for_month": entries,
        "last_heading": headings[-1] if headings else None,
    }


def read_records(month: str) -> list[dict[str, Any]]:
    if not RUN_DIR.exists():
        return []
    records: list[dict[str, Any]] = []
    for path in sorted(RUN_DIR.glob(f"{month}-*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(payload, dict):
            records.append(payload)
    return records


def main() -> int:
    now = local_now()
    expected = expected_run_time(now)
    month = f"{expected:%Y-%m}"
    result: dict[str, Any] = {
        "checked_at": now.isoformat(timespec="seconds"),
        "expected_run_at": expected.isoformat(timespec="seconds"),
        "expected_month": month,
        "memory": memory_info(month),
        "evidence": "none",
        "verdict": "missing",
        "reason": (
            "Keine Laufdatei und kein Memory-Laufeintrag im aktuellen Kalendermonat; "
            "der planmaessige Lauf ist nicht nachgewiesen."
        ),
    }
    records = read_records(month)
    result["run_records"] = len(records)
    if records:
        result["evidence"] = "run_record"
        newest = records[-1]
        result["record"] = newest
        status = str(newest.get("status", ""))
        started = newest.get("started_at")
        if status == "completed":
            result["verdict"] = "completed"
            result["reason"] = "Laufdatei mit Status completed vorhanden."
        elif status == "failed":
            result["verdict"] = "failed"
            result["reason"] = "Laufdatei mit Status failed vorhanden."
        elif started:
            try:
                start = dt.datetime.fromisoformat(str(started))
                age_min = (now - start).total_seconds() / 60
                result["age_minutes"] = round(age_min, 1)
                result["verdict"] = "stalled" if age_min > 60 else "running"
                result["reason"] = "Laufgestartet, aber kein Abschlussvermerk."
            except ValueError:
                result["verdict"] = "unknown"
                result["reason"] = "Zeitstempel der Laufdatei nicht lesbar."
        else:
            result["verdict"] = "unknown"
            result["reason"] = "Laufdatei ohne Status und ohne Zeitstempel."
    elif result["memory"]["has_entry_for_month"]:
        result["evidence"] = "memory"
        result["verdict"] = "completed"
        result["reason"] = "Kein Laufprotokoll, aber ein Memory-Laufeintrag im aktuellen Monat."
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    main()
