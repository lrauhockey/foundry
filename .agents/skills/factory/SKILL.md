---
name: factory
description: Run the self-improving software factory. Use when the user types /factory (or $factory) followed by a feature, plan <goal>, next, answer <job-id> <answers>, approve <job-id>, rework <job-id> <note>, resume <job-id>, audit, review [days], tools, models, or improve [approve|reject|revert <id> | note "<text>"]. This session becomes the orchestrator of the spec → build → review → approve → learn loop.
---

# Factory

Read `factory/playbook.md` in full and follow it. It tells you when to read
`factory/playbook-xreview.md` and `factory/playbook-improve.md`; read those only
then. It is the factory's single source of truth and the coach may have changed it since your last run, so
never work from memory. This file only finds how your tool carries it out.

1. **Which tool are you?** If `runtime` in `factory/config.json` is set to
   anything but `auto`, use that. Otherwise use the tool you are running in, as
   your own instructions name it. Don't judge by the folders in the repo: every
   tool's folders are there.

   | You are | `runtime` |
   | --- | --- |
   | Claude Code | `claude-code` |
   | OpenAI Codex | `codex` |
   | GitHub Copilot (CLI or editor) | `copilot` |
   | Google Antigravity | `antigravity` |
   | Grok Build | `grok` |
   | OpenCode | `opencode` |
   | anything else, or you can't tell | `other` |

2. Read `factory/runtimes/common.md`, then `factory/runtimes/<runtime>.md` if
   there is one.
3. Tell the user which runtime you are using, in one line, and write it as
   `runtime` in `job.json` and metrics. If
   `review_tool` or `reviewers` in the config send any reviewer to another tool
   (or name a panel of tools), say which, and which model if one is named, in
   the same line.
