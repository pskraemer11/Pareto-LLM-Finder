# Security Policy

## Scope

This repository contains the weekly price and benchmark comparison for OpenRouter language models: the refresh script `automation/refresh_workbook.py`, the review helper under `skills/monthly-price-benchmark-workbook/scripts/`, the Git hooks, and the GitHub workflows. It runs locally as a workbook generator; it provides no network service and no sandbox.

## Supported Versions

Only the current `main` branch is supported. Historical commits and local backups are not maintained versions.

## Reporting a Vulnerability

Report security issues through the repository's GitHub **Security → Report a vulnerability** (Private Advisory) feature. Please do not open a public issue for security questions.

Include:

- the affected file, script, or commit,
- operating system and Python version,
- a short reproduction or description of the expected and actual behavior.

Do not include API keys, access tokens, passwords, or personal data in reports, logs, screenshots, or sample files. Replace them with placeholders. The project never stores credentials in tracked files; secrets are read from environment variables only.

## Out of Scope

- Local machine configuration, Windows Task Scheduler tasks, and files outside this repository (for example private data under the gitignored `data/`, `backups/`, or `external/` folders).
- Vulnerabilities in third-party services (Artificial Analysis, OpenRouter, GitHub Actions runners) that are not caused by this repository.
- Issues requiring a compromised local account or write access to the working copy.
