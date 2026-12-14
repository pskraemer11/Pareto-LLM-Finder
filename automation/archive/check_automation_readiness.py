#!/usr/bin/env python3
"""Betriebsbereitschaft der Monatsautomation pruefen (read-only, archiviert).

Historische Fassung aus der Codex-Zeit; seit 14.12.2026 in `automation/archive/`.
Sie prueft die damalige Automation in `~/.codex/automations/` und die Anmeldeaufgabe
der Codex-App, nicht den aktiven OpenCode-Ablauf. Der Projektwurzelpfad ist an den
neuen Ablageort angepasst, damit die Datei nur noch gelesen und notfalls nachvollzogen
werden kann.

Prueft Konfiguration, Zielprojekt, Modell, Submodul, Skill, Memory, Manifest-Pruefnachweis
und die Anmeldeaufgabe. Mit --online werden zusaetzlich die beiden Quell-Endpunkte geprueft.

Aufruf:
    python automation\\archive\\check_automation_readiness.py
    python automation\\archive\\check_automation_readiness.py --online
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import tomllib
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODEX_HOME = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
AUTOMATION_ID = "monatlicher-preis-und-benchmark-abgleich"
WATCHDOG_ID = f"{AUTOMATION_ID}-watchdog"
CANON = ROOT
BENCH_REPO = Path.home() / "Python-Projekte" / "Benchmarks"
PROJECT_ID = "01a135c2-1b1e-7272-adbd-ce2c3ff9b76a"
SKILL = Path.home() / ".agents" / "skills" / "monthly-price-benchmark-workbook"

results: list[tuple[str, str, str]] = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    results.append(("OK" if ok else "FEHLER", name, detail))
    return ok


def toml(path: Path) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def git(*args: str, cwd: Path | None = None) -> str:
    out = subprocess.run(
        ["git", *args], cwd=str(cwd or ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    return out.stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="Quell-Endpunkte zusaetzlich live pruefen")
    args = parser.parse_args()

    # 1) Automationskonfiguration
    for label, folder, want_rrule in (
        ("Haupt", AUTOMATION_ID, "BYMONTHDAY=1;BYHOUR=14"),
        ("Wächter", WATCHDOG_ID, "BYMONTHDAY=2;BYHOUR=14"),
    ):
        path = CODEX_HOME / "automations" / folder / "automation.toml"
        if not check(f"{label}: automation.toml vorhanden", path.exists(), str(path)):
            continue
        d = toml(path)
        check(f"{label}: status ACTIVE", d.get("status") == "ACTIVE", str(d.get("status")))
        check(f"{label}: Termin", want_rrule in d.get("rrule", ""), d.get("rrule", ""))
        check(f"{label}: cwd nur kanonischer Ordner", d.get("cwds") == [str(CANON)], str(d.get("cwds")))
        check(f"{label}: Zielprojekt", d.get("target", {}).get("project_id") == PROJECT_ID, str(d.get("target")))
        check(f"{label}: Modell gesetzt", bool(d.get("model")), str(d.get("model")))

    # 2) Zielprojekt in der App registriert
    state = CODEX_HOME / "state_5.sqlite"
    if state.exists():
        con = sqlite3.connect(f"file:{state.as_posix()}?mode=ro", uri=True)
        row = con.execute("select name from projects where id = ?", (PROJECT_ID,)).fetchone()
        con.close()
        check("Zielprojekt in der App registriert", row is not None, row[0] if row else PROJECT_ID)
    else:
        check("state_5.sqlite lesbar", False, str(state))

    # 3) Modell im Katalog
    catalog = CODEX_HOME / "proxy-catalog.json"
    if catalog.exists():
        ids = re.findall(r'"slug"\s*:\s*"([^"]+)"', catalog.read_text(encoding="utf-8"))
        model = toml(CODEX_HOME / "automations" / AUTOMATION_ID / "automation.toml")["model"]
        check("Modell im Proxy-Katalog", model in ids, model)
    else:
        check("proxy-catalog.json lesbar", False, str(catalog))

    # 4) Submodul
    sub = ROOT / "external" / "benchmarks"
    check("Submodul eingetragen", (ROOT / ".gitmodules").exists() and sub.exists())
    if sub.exists():
        pointer = git("rev-parse", "HEAD:external/benchmarks")
        head = git("rev-parse", "HEAD", cwd=sub)
        check("Submodul-Pointer = Benchmarks-HEAD", pointer == head, f"{pointer[:7]} / {head[:7]}")
        if BENCH_REPO.exists():
            bench_head = git("rev-parse", "HEAD", cwd=BENCH_REPO)
            check("Benchmarks-HEAD = Submodul-HEAD", bench_head == head, f"{bench_head[:7]} / {head[:7]}")
        for mod in ("model_identity", "benchmark_config"):
            check(f"Modul importierbar: {mod}", (sub / "src" / f"{mod}.py").exists(), str(sub / "src" / f"{mod}.py"))

    # 5) Skill und Memory
    check("SKILL.md vorhanden", (SKILL / "SKILL.md").exists())
    check("references/policy.md vorhanden", (SKILL / "references" / "policy.md").exists())
    if (SKILL / "SKILL.md").exists():
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        check("Skill verweist auf das Submodul", "external/benchmarks/src" in text)
    app_mem = CODEX_HOME / "automations" / AUTOMATION_ID / "memory.md"
    proj_mem = ROOT / "automation" / "memory.md"
    if app_mem.exists() and proj_mem.exists():
        h1 = hashlib.sha256(app_mem.read_bytes()).hexdigest()
        h2 = hashlib.sha256(proj_mem.read_bytes()).hexdigest()
        check("Memory App = Memory Projekt", h1 == h2, f"{h1[:12]} / {h2[:12]}")

    # 6) Manifest-Pruefnachweis
    manifest = ROOT / "PROJECT_MANIFEST.md"
    if manifest.exists():
        rows = re.findall(r"^\| `([^`]+)` \| `([0-9A-F]{64})` \|$", manifest.read_text(encoding="utf-8"), re.M)
        missing = [r for r, _ in rows if not (ROOT / r).exists()]
        drifted = []
        for rel, expected in rows:
            path = ROOT / rel
            if path.exists():
                if hashlib.sha256(path.read_bytes()).hexdigest().upper() != expected:
                    drifted.append(rel)
        check(
            "Manifest-Pruefnachweis", not missing and not drifted, f"fehlend={len(missing)} abweichend={len(drifted)}"
        )

    # 7) Anmeldeaufgabe
    task = subprocess.run(
        ["schtasks", "/Query", "/TN", "Codex Desktop Autostart (Monatslauf)"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    check(
        "Anmeldeaufgabe vorhanden",
        task.returncode == 0,
        task.stdout.strip().splitlines()[0] if task.stdout.strip() else "",
    )

    # 8) optional: Endpunkte
    if args.online:
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                aa_key = winreg.QueryValueEx(k, "ARTIFICIAL_ANALYSIS_API_KEY")[0]
                or_key = winreg.QueryValueEx(k, "OPENROUTER_API_KEY")[0]
            req = urllib.request.Request(
                "https://artificialanalysis.ai/api/v2/language/models/free?page=1",
                headers={"Accept": "application/json", "x-api-key": aa_key},
            )
            with urllib.request.urlopen(req, timeout=45) as r:
                payload = json.load(r)
            check(
                "AA-Free-API erreichbar", r.status == 200, f"HTTP {r.status}, {len(payload.get('data') or [])} Modelle"
            )
            req2 = urllib.request.Request(
                "https://openrouter.ai/api/v1/benchmarks?source=artificial-analysis&task_type=intelligence",
                headers={"Accept": "application/json", "Authorization": f"Bearer {or_key}"},
            )
            with urllib.request.urlopen(req2, timeout=45) as r2:
                payload2 = json.load(r2)
            check(
                "OpenRouter-Benchmark-API erreichbar",
                r2.status == 200,
                f"HTTP {r2.status}, model_count={(payload2.get('meta') or {}).get('model_count')}",
            )
        except Exception as exc:
            check("Online-Pruefung", False, f"{type(exc).__name__}: {exc}")

    failed = [r for r in results if r[0] != "OK"]
    for status, name, detail in results:
        marker = "OK   " if status == "OK" else "FEHLER"
        print(f"[{marker}] {name}" + (f" - {detail}" if detail else ""))
    print()
    print(f"{len(results) - len(failed)} von {len(results)} Pruefungen bestanden.")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
