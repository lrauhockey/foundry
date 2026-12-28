# AGENTS.md

Every factory role reads this file.

## Overview
Foundry: a template that installs a self-improving software factory into other
repos. `kit/` is the source of everything that is installed (`kit/factory/` roles,
playbook, scripts; `kit/.claude/`, `kit/.agents/`, `kit/.opencode/`). `bin/foundry`
is the CLI, `web/` the local web UI, `install.sh` the installer, `tests/` the tests,
`docs/` and `README.md` the documentation.

**Change `kit/`, never the installed `factory/`, `.claude/`, `.agents/` or
`.opencode/` copies at the repo root.** Those are this repo's own working install;
edits there never reach users. Change `factory/backlog.md`, `factory/config.json`
and `factory/lessons-repo.md` only through the factory itself.

## Project-local skills
These three skills are for working on Foundry itself. They are not copied into
`kit/` and must not be installed into other repos. Keep `.agents/skills/<name>/`
and `.claude/skills/<name>/` identical. OpenCode loads the matching file in
`.opencode/commands/`.

- `/design-principles` — durable principles for decisions in this project
- `/project-goals` — how to measure success of Foundry and each subsystem
- `/empirical-research` — evaluate a new ask against those skills, with a check

Read them before a non-trivial design choice, a success claim, or a new feature
ask. The installed `factory/principles/` files still apply to code a factory job
builds.

## Fresh checkout setup
`python3 -m venv venv && venv/bin/pip install -r web/requirements.txt` if `web/requirements.txt` exists; otherwise symlink or reuse the main checkout's `venv/`. No `.env` is needed; never create or commit one.

## Dev server
`bin/foundry web --port <port>` (local only). Most changes are playbook, role and script text and need no server.

## Validation
- Tests: `bash tests/test-scripts.sh` (prints "all passed"; a "Terminated: 15 ... foundry web" line is normal) and `venv/bin/python tests/test_web.py` (16 tests, about 2 minutes, run when `web/` or `bin/foundry` changed).
- Build: none.
- Lint (single file): `python3 -m py_compile <file>` for Python; scripts under `kit/factory/` are stdlib only.
- Type-check: none.

## Conventions
- Surgical changes; match the existing style. Prompt files have word budgets: shorten before adding (`python3 factory/report.py prompts`).
- The playbook is the same for every runtime; tool-specific text goes in `kit/factory/runtimes/<tool>.md`.
- A new kit file also needs: `bin/foundry` sensitive list if it executes or shapes agents, a test in `tests/test-scripts.sh`, and a README/`docs/IMPROVEMENTS.md` line.
- Bump `VERSION` for a released change.
- This repo is public: never commit an API key, the owner's email address, a Tailscale sign-in or a tailnet hostname. Scan the staged diff for those before any commit.
- Commit, merge and push only when the user asks. Nothing is ever pushed by the factory.
