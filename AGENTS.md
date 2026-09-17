# AGENTS.md

This file gives AI coding agents (Claude Code, Cursor, Codex, Hermes, etc.) the
context they need to work productively in this repo. Read it before touching
anything.

## What this project is

An MCP server + HTTP bridge for managing client intake and form completion across reentry programs. Built to pair with browser automation tools so case workers can onboard clients and fill program forms without touching a database.

## Repository layout

Top-level layout:

Directories:
- `templates/`
- `tests/`

Key files:
- `AGENTS.md`
- `CODE_OF_CONDUCT.md`
- `CONTRIBUTING.md`
- `Makefile`
- `SECURITY.md`
- `http_bridge.py`
- `requirements.txt`
- `server.py`

## Hard rules for agents

- Sensitive demographic data — never log PII even in debug. The intake flow strips PII at the boundary.
- Form templates live in `templates/`. New forms need a corresponding test in `tests/test_<form>.py`.
- `http_bridge.py` is the only public surface; everything else is server-internal.

## Making a safe change

1. Read `README.md` first.
2. Match the project's existing style — read two adjacent files before writing yours.
3. If there is a `CLAUDE.md`, it overrides this file for Claude-specific guidance.
4. Run the test suite (`make test`, `pytest`, or repo-equivalent). If there is no test suite, say so in the PR.
5. Keep `git status` clean — no stray `.bak`, log, or debug files staged.

## Common failure modes

- Form field names drift between versions. Pin the schema version in the template, not in the bridge.

## Project status

This is a public repository. I welcome issues and pull requests — see `CONTRIBUTING.md`
for guidelines and `SECURITY.md` for reporting vulnerabilities.
