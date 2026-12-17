"""Read-only status of the latest weekly run, independent of the agent harness.

The verdict is derived from the run records written by automation/start_monthly_run.ps1
and from the run entries in automation/memory.md. No Codex or OpenCode database is read.
Exit code 0 always; the caller reads the JSON verdict.

A run record proves the due-time schedule only with a valid, non-future timestamp at or
after the due Monday 14:00. Its status is the wrapper process status; the factual run
status comes from the memory entry linked by the same run id (Lauf-ID). A memory entry
counts only with a documented run date and time (not in the future), an explicitly
labelled line-anchored status field, and it is compared with the record by time so the
latest run wins.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "review" / "monthly-runs"
MEMORY_FILE = ROOT / "automation" / "memory.md"
RUN_WORDS = ("Lauf", "Refresh", "Workbook", "Nachhollauf", "Vollperioden")
DUE_TIME = dt.time(14, 0)
SUCCESS_STATUSES = frozenset({"SUCCESS", "PARTIAL_SUCCESS", "NO_UPDATE"})
_EPOCH = dt.datetime.min.replace(tzinfo=dt.UTC)
_FIRST_DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2}|\d{2}\.\d{2}\.\d{4})\b")
_TIME_AFTER_DATE_RE = re.compile(r"^[ \t]+(\d{1,2}):(\d{2})\b")
_STATUS_FIELD_RE = re.compile(
    r"^[ \t]*(?:[-*][ \t]+)?(?:\*\*)?Status(?:\*\*)?[ \t]*[:=]?[ \t]*`?"
    r"(PARTIAL_SUCCESS|NO_UPDATE|SUCCESS|FAILED)`?(?=\b|[.:])",
    re.M,
)
_RUN_ID_FIELD_RE = re.compile(
    r"^[ \t]*(?:[-*][ \t]+)?(?:\*\*)?(?:Lauf-ID|Run-ID)(?:\*\*)?[ \t]*:[ \t]*`?"
    r"([A-Za-z0-9._:-]+)`?[ \t]*$",
    re.M,
)


def local_now() -> dt.datetime:
    return dt.datetime.now().astimezone()


def expected_run_time(now: dt.datetime) -> dt.datetime:
    monday = now.date() - dt.timedelta(days=now.weekday())
    candidate = dt.datetime.combine(monday, DUE_TIME).astimezone()
    if now < candidate:
        candidate = dt.datetime.combine(monday - dt.timedelta(days=7), DUE_TIME).astimezone()
    return candidate


def _heading_date_and_time(heading: str) -> tuple[dt.date | None, dt.time | None]:
    """Read the run date as the first date token; a time counts only directly after it."""
    match = _FIRST_DATE_RE.search(heading)
    if match is None:
        return None, None
    text = match.group(1)
    try:
        if "-" in text:
            date = dt.date.fromisoformat(text)
        else:
            date = dt.datetime.strptime(text, "%d.%m.%Y").date()
    except ValueError:
        return None, None
    tail = heading[match.end() :]
    time_match = _TIME_AFTER_DATE_RE.match(tail)
    if time_match is None:
        return date, None
    hour, minute = int(time_match.group(1)), int(time_match.group(2))
    if 0 <= hour < 24 and 0 <= minute < 60:
        return date, dt.time(hour, minute)
    return date, None


def _classify_heading(
    heading: str, week_start: dt.date, week_end: dt.date, now: dt.datetime
) -> tuple[str, dt.datetime | None, dt.date | None]:
    date, heading_time = _heading_date_and_time(heading)
    if date is None:
        return "out_of_week", None, None
    if date > now.date():
        return "unverified", None, date
    if not (week_start <= date <= week_end):
        return "out_of_week", None, date
    if heading_time is None:
        return "unverified", None, date
    run_at = dt.datetime.combine(date, heading_time).astimezone()
    if date == week_start and heading_time < DUE_TIME:
        return "premature", None, date
    if run_at > now:
        return "unverified", None, date
    return "due", run_at, date


def _memory_blocks(text: str) -> list[tuple[str, str]]:
    blocks: list[tuple[str, str]] = []
    heading: str | None = None
    body: list[str] = []
    for line in text.splitlines():
        if line.startswith("## "):
            if heading is not None:
                blocks.append((heading, "\n".join(body)))
            heading = line.strip()
            body = []
        elif heading is not None:
            body.append(line)
    if heading is not None:
        blocks.append((heading, "\n".join(body)))
    return blocks


def _entry_status(body: str) -> str | None:
    # Only a line-anchored, explicitly labelled status field counts.
    match = _STATUS_FIELD_RE.search(body)
    return match.group(1) if match else None


def _entry_run_id(body: str) -> str | None:
    match = _RUN_ID_FIELD_RE.search(body)
    return match.group(1) if match else None


def _parse_timestamp(value: object) -> dt.datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.astimezone()
    return parsed


def _entry_time(entry: dict[str, Any]) -> dt.datetime:
    parsed = _parse_timestamp(entry.get("run_at"))
    return parsed if parsed is not None else _EPOCH


def _same_minute(first: dt.datetime, second: dt.datetime) -> bool:
    a = first.astimezone().replace(second=0, microsecond=0)
    b = second.astimezone().replace(second=0, microsecond=0)
    return a == b


def _latest_entry(entries: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not entries:
        return None
    _, latest = max(enumerate(entries), key=lambda pair: (_entry_time(pair[1]), pair[0]))
    return latest


def _find_entry_by_run_id(entries: list[dict[str, Any]], run_id: str | None) -> dict[str, Any] | None:
    if not run_id:
        return None
    for entry in entries:
        if entry.get("run_id") == run_id:
            return entry
    return None


def memory_info(week_start: dt.date, week_end: dt.date, now: dt.datetime | None = None) -> dict[str, Any]:
    current = now if now is not None else local_now()
    headings: list[str] = []
    entries: list[dict[str, Any]] = []
    unverified: list[dict[str, Any]] = []
    if MEMORY_FILE.exists():
        text = MEMORY_FILE.read_text(encoding="utf-8", errors="replace")
        blocks = _memory_blocks(text)
        headings = [heading for heading, _ in blocks]
        for heading, body in blocks:
            if not any(word in heading for word in RUN_WORDS):
                continue
            kind, run_at, date = _classify_heading(heading, week_start, week_end, current)
            if kind in {"out_of_week", "premature"}:
                continue
            item = {
                "heading": heading,
                "status": _entry_status(body),
                "run_id": _entry_run_id(body),
                "run_at": run_at.isoformat() if run_at is not None else None,
                "date": date.isoformat() if date is not None else None,
            }
            if kind == "unverified":
                unverified.append(item)
            else:
                entries.append(item)
    return {
        "file_present": MEMORY_FILE.exists(),
        "has_entry_for_week": bool(entries),
        "run_entries_for_week": [entry["heading"] for entry in entries],
        "entries": entries,
        "unverified_entries": unverified,
        "last_heading": headings[-1] if headings else None,
    }


def read_records(week_start: dt.date, week_end: dt.date) -> list[dict[str, Any]]:
    if not RUN_DIR.exists():
        return []
    records: list[dict[str, Any]] = []
    for path in sorted(RUN_DIR.glob("*.json")):
        try:
            file_date = dt.date.fromisoformat(path.stem)
        except ValueError:
            continue
        if not week_start <= file_date <= week_end:
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(payload, dict):
            records.append({"_file_date": file_date.isoformat(), **payload})
    return records


def _public_record(record: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in record.items() if not key.startswith("_")}


def _record_start(record: dict[str, Any]) -> dt.datetime | None:
    for key in ("started_at", "finished_at"):
        raw = record.get(key)
        if raw not in (None, ""):
            return _parse_timestamp(raw)
    return None


def main() -> int:
    now = local_now()
    expected = expected_run_time(now)
    week_start = expected.date()
    week_end = week_start + dt.timedelta(days=6)
    iso = week_start.isocalendar()
    expected_week = f"{iso.year}-W{iso.week:02d}"
    result: dict[str, Any] = {
        "checked_at": now.isoformat(timespec="seconds"),
        "expected_run_at": expected.isoformat(timespec="seconds"),
        "expected_week": expected_week,
        "expected_week_start": week_start.isoformat(),
        "expected_week_end": week_end.isoformat(),
        "memory": memory_info(week_start, week_end, now),
        "evidence": "none",
        "verdict": "missing",
        "reason": (
            "Keine Laufdatei und kein Memory-Laufeintrag in der erwarteten Kalenderwoche; "
            "der planmaessige Lauf ist nicht nachgewiesen."
        ),
    }
    records = read_records(week_start, week_end)
    record_events: list[dict[str, Any]] = []
    unverified_records: list[dict[str, Any]] = []
    premature = 0
    for record in records:
        started = _record_start(record)
        if started is None or started > now:
            unverified_records.append(record)
            continue
        if started < expected:
            premature += 1
            continue
        finished = _parse_timestamp(record.get("finished_at"))
        if finished is None or finished < started or finished > now:
            finished = started
        record_events.append({"record": record, "started": started, "finished": finished})
    result["run_records"] = len(record_events)
    if premature:
        result["premature_records"] = premature
    if unverified_records:
        result["unverified_records"] = len(unverified_records)
    entries = result["memory"]["entries"]
    unverified_entries = result["memory"]["unverified_entries"]
    record_ids = {
        str(event["record"].get("run_id", "")).strip()
        for event in record_events
        if str(event["record"].get("run_id", "")).strip()
    }
    standalone_entries = [entry for entry in entries if not (entry.get("run_id") and entry["run_id"] in record_ids)]
    newest_record = (
        max(record_events, key=lambda event: (event["finished"], event["started"])) if record_events else None
    )
    newest_standalone = _latest_entry(standalone_entries)
    mode = ""
    selected_time: dt.datetime | None = None
    if newest_record is None:
        if entries and newest_standalone is not None:
            mode = "memory"
            selected_time = _entry_time(newest_standalone)
    elif newest_standalone is not None:
        if _same_minute(newest_record["finished"], _entry_time(newest_standalone)):
            mode = "ambiguous"
            selected_time = newest_record["finished"]
        elif _entry_time(newest_standalone) > newest_record["finished"]:
            mode = "memory"
            selected_time = _entry_time(newest_standalone)
        else:
            mode = "record"
            selected_time = newest_record["finished"]
    else:
        mode = "record"
        selected_time = newest_record["finished"]
    if mode not in {"", "ambiguous"} and selected_time is not None:
        selected_date = selected_time.astimezone().date()
        potentially_newer = [
            entry
            for entry in unverified_entries
            if entry.get("date") is not None and dt.date.fromisoformat(entry["date"]) >= selected_date
        ]
        potentially_newer_records = [
            record for record in unverified_records if dt.date.fromisoformat(record["_file_date"]) >= selected_date
        ]
        if potentially_newer or potentially_newer_records:
            mode = "newer_unverified"
            result["_newer_unverified_record"] = potentially_newer_records[-1] if potentially_newer_records else None
    if mode == "ambiguous" and newest_record is not None:
        result["evidence"] = "run_record"
        result["record"] = _public_record(newest_record["record"])
        result["verdict"] = "unknown"
        result["reason"] = (
            "Zeitliche Reihenfolge zwischen Laufdatei und Memory-Eintrag ist in derselben Minute nicht eindeutig."
        )
    elif mode == "newer_unverified":
        newer_record = result.pop("_newer_unverified_record", None)
        if newer_record is not None:
            result["evidence"] = "run_record"
            result["record"] = _public_record(newer_record)
        else:
            result["evidence"] = "memory"
        result["verdict"] = "unknown"
        result["reason"] = (
            "Es gibt einen zeitlich nicht einordenbaren Memory-Eintrag oder eine Laufdatei, "
            "die nicht aelter als der juengste belegte Lauf ist."
        )
    elif mode == "memory" and (chosen := (newest_standalone or _latest_entry(entries))) is not None:
        result["evidence"] = "memory"
        result["run_status"] = chosen["status"]
        result["run_id"] = chosen["run_id"]
        if chosen["status"] == "FAILED":
            result["verdict"] = "failed"
            result["reason"] = "Memory-Laufeintrag nennt Status FAILED."
        elif chosen["status"] in SUCCESS_STATUSES:
            result["verdict"] = "completed"
            result["reason"] = (
                f"Kein Laufprotokoll, aber ein Memory-Laufeintrag mit Status {chosen['status']} "
                "in der erwarteten Kalenderwoche."
            )
        else:
            result["verdict"] = "unknown"
            result["reason"] = "Memory-Laufeintrag ohne dokumentierten Laufstatus."
    elif mode == "record" and newest_record is not None:
        record = newest_record["record"]
        result["evidence"] = "run_record"
        result["record"] = _public_record(record)
        status = str(record.get("status", ""))
        run_id = str(record.get("run_id", "")).strip() or None
        matched = _find_entry_by_run_id(entries, run_id)
        matched_unverified = _find_entry_by_run_id(unverified_entries, run_id)
        result["process_status"] = status or None
        result["run_id"] = run_id
        result["run_status"] = matched["status"] if matched else None
        if status == "completed":
            if not run_id:
                result["verdict"] = "unknown"
                result["reason"] = (
                    "Laufdatei completed, aber ohne Lauf-ID; Zuordnung zum Memory-Eintrag nicht moeglich."
                )
            elif matched is None:
                result["verdict"] = "unknown"
                if matched_unverified is not None:
                    result["reason"] = (
                        "Laufdatei completed, aber der Memory-Eintrag mit passender Lauf-ID "
                        "hat keinen ausreichenden Zeitnachweis."
                    )
                else:
                    result["reason"] = "Laufdatei completed, aber kein Memory-Eintrag mit passender Lauf-ID."
            elif matched["status"] == "FAILED":
                result["verdict"] = "failed"
                result["reason"] = "Prozesslauf beendet, aber der Memory-Eintrag meldet Status FAILED."
            elif matched["status"] in SUCCESS_STATUSES:
                result["verdict"] = "completed"
                result["reason"] = (
                    f"Laufdatei completed; Memory-Eintrag mit passender Lauf-ID nennt Status {matched['status']}."
                )
            else:
                result["verdict"] = "unknown"
                result["reason"] = "Memory-Eintrag mit passender Lauf-ID nennt keinen dokumentierten Laufstatus."
        elif status == "failed":
            result["verdict"] = "failed"
            result["reason"] = "Laufdatei mit Prozessstatus failed vorhanden."
        elif record.get("started_at"):
            start = _parse_timestamp(record.get("started_at"))
            if start is None:
                result["verdict"] = "unknown"
                result["reason"] = "Zeitstempel der Laufdatei nicht lesbar."
            else:
                age_min = (now - start).total_seconds() / 60
                result["age_minutes"] = round(age_min, 1)
                result["verdict"] = "stalled" if age_min > 60 else "running"
                result["reason"] = "Laufgestartet, aber kein Abschlussvermerk."
        else:
            result["verdict"] = "unknown"
            result["reason"] = "Laufdatei ohne Status und ohne Zeitstempel."
    elif unverified_entries:
        result["evidence"] = "memory"
        result["verdict"] = "unknown"
        result["reason"] = (
            "Memory-Laufeintrag ohne ausreichenden Zeitnachweis (Datum/Uhrzeit gegen Faelligkeit und jetzt)."
        )
    elif unverified_records:
        result["evidence"] = "run_record"
        result["record"] = _public_record(unverified_records[-1])
        result["verdict"] = "unknown"
        result["reason"] = "Laufdatei ohne gueltigen, nicht in der Zukunft liegenden Zeitstempel."
    elif premature:
        result["reason"] = (
            "Nur Laufdateien vor dem faelligen Termin (Montag 14:00 Uhr) vorhanden; "
            "der planmaessige Lauf ist nicht nachgewiesen."
        )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    main()
