# -*- coding: utf-8 -*-
"""Prueft den Status des letzten planmaessigen Monatslaufs der Automation.

Read-only: liest ausschliesslich die Codex-State-Datenbanken und die
Automation-Memory-Datei. Exitcode 0 bei erfolgreicher Pruefung, 1 bei einem
Prueffehler (der Aufrufer soll dann 'unknown' annehmen).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sqlite3
from pathlib import Path

AUTOMATION_ID = "monatlicher-preis-und-benchmark-abgleich"
AUTOMATION_TITLE_MARKER = f"Automation ID: {AUTOMATION_ID}\n"
CODEX_HOME = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
STATE_DB = CODEX_HOME / "state_5.sqlite"
HISTORY_DB = CODEX_HOME / "thread_history_1.sqlite"
MEMORY_FILE = CODEX_HOME / "automations" / AUTOMATION_ID / "memory.md"
WATCHDOG_ID = f"{AUTOMATION_ID}-watchdog"
WATCHDOG_MEMORY_FILE = CODEX_HOME / "automations" / WATCHDOG_ID / "memory.md"


def local_now() -> dt.datetime:
    return dt.datetime.now().astimezone()


def expected_run_time(now: dt.datetime) -> dt.datetime:
    """Der planmaessige Termin ist der 1. des Monats um 14:00 lokal."""
    return now.replace(day=1, hour=14, minute=0, second=0, microsecond=0)


def read_only(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)


def find_monthly_threads() -> list[dict]:
    if not STATE_DB.exists():
        return []
    con = read_only(STATE_DB)
    try:
        rows = con.execute(
            "SELECT id, title, cwd, created_at_ms, updated_at_ms FROM threads "
            "WHERE thread_source = 'automation' AND title LIKE ? ORDER BY created_at_ms DESC",
            (f"%{AUTOMATION_TITLE_MARKER}%",),
        ).fetchall()
    finally:
        con.close()
    out = []
    for thread_id, title, cwd, created_ms, updated_ms in rows:
        out.append(
            {
                "thread_id": thread_id,
                "cwd": cwd,
                "created_at": dt.datetime.fromtimestamp(created_ms / 1000).astimezone().isoformat(timespec="seconds"),
                "updated_at": dt.datetime.fromtimestamp(updated_ms / 1000).astimezone().isoformat(timespec="seconds"),
                "created_ms": created_ms,
            }
        )
    return out


def turn_status(thread_id: str) -> list[dict]:
    if not HISTORY_DB.exists():
        return []
    con = read_only(HISTORY_DB)
    try:
        rows = con.execute(
            "SELECT turn_id, status, started_at, completed_at FROM thread_turns WHERE thread_id = ?",
            (thread_id,),
        ).fetchall()
    finally:
        con.close()
    turns = []
    for turn_id, status, started, completed in rows:
        turns.append(
            {
                "turn_id": turn_id,
                "status": status,
                "started_at": dt.datetime.fromtimestamp(started).astimezone().isoformat(timespec="seconds") if started else None,
                "completed_at": dt.datetime.fromtimestamp(completed).astimezone().isoformat(timespec="seconds") if completed else None,
            }
        )
    return turns


def _headings(path: Path) -> list[str]:
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    return [line.strip() for line in text.splitlines() if line.startswith("## ")]


def memory_month_marker(now: dt.datetime) -> dict:
    marker = f"{now:%Y-%m}"
    headings = _headings(MEMORY_FILE)
    info = {
        "month": marker,
        "file_present": MEMORY_FILE.exists(),
        "has_entry_for_month": False,
        "last_heading": headings[-1] if headings else None,
    }
    # Ein Laufeintrag enthaelt den Monat und ein Lauf-Stichwort; Konfigurations-
    # oder Dokumentationsabschnitte zaehlen nicht als Laufnachweis.
    run_words = ("Lauf", "Refresh", "Workbook", "Nachbesserung", "Vollperioden")
    run_headings = [h for h in headings if marker in h and any(w in h for w in run_words)]
    info["has_entry_for_month"] = bool(run_headings)
    info["run_entries_for_month"] = run_headings
    info["heading_count"] = len(headings)

    watchdog_headings = _headings(WATCHDOG_MEMORY_FILE)
    catchup = [h for h in watchdog_headings if marker in h and "Nachhollauf" in h]
    info["watchdog_catchup_entry"] = bool(catchup)
    info["watchdog_catchup_entries"] = catchup
    return info


def main() -> int:
    now = local_now()
    expected = expected_run_time(now)
    result = {
        "automation_id": AUTOMATION_ID,
        "checked_at": now.isoformat(timespec="seconds"),
        "expected_run_at": expected.isoformat(timespec="seconds"),
        "expected_month": f"{expected:%Y-%m}",
        "verdict": "unknown",
        "reason": "",
        "memory": memory_month_marker(expected),
    }
    try:
        threads = find_monthly_threads()
        result["monthly_thread_count"] = len(threads)
        current = [t for t in threads if t["created_ms"] >= int(expected.timestamp() * 1000)]
        if not current:
            result["verdict"] = "missing"
            result["reason"] = "Kein Automations-Thread im aktuellen Kalendermonat gefunden."
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0

        newest = current[0]
        result["thread"] = newest
        turns = turn_status(newest["thread_id"])
        result["turns"] = turns
        if not turns:
            result["verdict"] = "unknown"
            result["reason"] = "Thread vorhanden, aber keine Turn-Informationen lesbar."
        else:
            last = turns[-1]
            age_min = (now - dt.datetime.fromisoformat(newest["created_at"])).total_seconds() / 60
            result["age_minutes"] = round(age_min, 1)
            main_entry = bool(result["memory"]["has_entry_for_month"])
            catchup_entry = bool(result["memory"].get("watchdog_catchup_entry"))
            result["completion_signals"] = {
                "main_turn_completed": last["status"] == "completed",
                "main_memory_run_entry": main_entry,
                "watchdog_catchup_entry": catchup_entry,
            }
            if last["status"] == "completed" or main_entry or catchup_entry:
                result["verdict"] = "completed"
                result["reason"] = "Laufnachweis vorhanden (Turn abgeschlossen, Memory-Eintrag oder Nachhollauf)."
            elif last["status"] == "inProgress":
                result["verdict"] = "stalled" if age_min > 60 else "running"
                result["reason"] = (
                    f"Turn steht seit {round(age_min, 1)} Minuten auf inProgress."
                    if result["verdict"] == "stalled"
                    else "Turn laeuft noch."
                )
            else:
                result["verdict"] = "failed"
                result["reason"] = f"Turn-Status: {last['status']}"
    except Exception as exc:  # Diagnose darf nie hart fehlschlagen
        result["verdict"] = "unknown"
        result["reason"] = f"Prueffehler: {type(exc).__name__}: {exc}"
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
