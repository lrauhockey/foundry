# Supported coding tools

The factory runs in six tools. They share the playbook, roles, lessons and
records, so an improvement learned in one applies in all of them, and teammates
can use different tools on the same repo.

## How the tool is chosen

You don't have to do anything. Run the command in your tool: the `factory` skill
identifies the tool, says which it is using, reads
`factory/runtimes/<tool>.md` and records it in the run's metrics.

To fix it instead, set `runtime` in `factory/config.json`:

| Value | Meaning |
| --- | --- |
| `auto` (default, or no key) | Detect it |
| `claude-code`, `codex`, `copilot`, `antigravity`, `grok`, `opencode` | Always use this one |
| `other` | A tool not listed: the agent plays every role itself |

The config is committed, so fix it only if everyone on the repo uses the same
tool.

## Starting a job

| Tool | Type | Skill it loads |
| --- | --- | --- |
| Claude Code | `/factory add a footer` | `.claude/skills/` |
| OpenAI Codex | `$factory add a footer` | `.agents/skills/` |
| GitHub Copilot CLI | `/factory add a footer` | `.claude/skills/` or `.agents/skills/` |
| Google Antigravity | `/factory add a footer` | `.agents/skills/` |
| Grok Build | `/factory add a footer` | `.claude/skills/` |
| OpenCode | `/factory add a footer` | `.opencode/commands/`, which reads the skill |

`/assess` works the same way (`$assess` in Codex). Both skill folders hold
identical files, so it makes no difference which one a tool picks.

## Differences

| Tool | How roles run | Reviews | Browser without `agent-browser` | What to set up |
| --- | --- | --- | --- | --- |
| Claude Code | a subagent per role, each with its own model | parallel | none | nothing |
| Codex | `worker` subagents | parallel | none | writable worktree folder, approvals (below) |
| Copilot | general-purpose subagents; in turn in an editor without them | parallel where supported | none | `/add-dir` if blocked |
| Antigravity | `self` subagents; in turn without them | parallel | built in | `/add-dir` if blocked |
| Grok Build | `general-purpose` subagents | parallel | none | nothing known |
| OpenCode | `general` subagents | parallel or one after another | none | a model that can use tools |

- **Models.** Only Claude Code picks a model per role (`.claude/agents/`). The
  others use your session's model for every role, so a weak model means weak
  reviews.
- **Added agents.** When the auditor adds a reviewer, its instructions are in
  `factory/roles/`, so every tool can run it.
- **Reviews in turn** are less independent: one agent grades its own work. The
  answer key and your approval matter more there.
- **Cost** differs by tool and model. Metrics record the tool for each run, so
  you can compare.

### The worktree folder

Each job works in `../<repo>-factory/<job-id>`, beside your repo, and commits
with git. A sandboxed tool may block both:

- **Codex**: its default sandbox keeps `.git` and `.agents` read-only. Start it
  with `codex --add-dir ../<repo>-factory` and expect to approve worktrees,
  commits, merges and changes under `.agents/`.
- **Antigravity, Copilot**: `/add-dir ../<repo>-factory`.

The factory asks you; it never switches a sandbox off.

## What has been tried

| Tool | Status, December 2026 |
| --- | --- |
| Claude Code | Used for real jobs. This tool detection was checked with `/factory improve` |
| OpenCode 1.1.26 | The skills and commands load. No job run yet |
| Antigravity | Ran roles in turn before. Subagent support is new and untried |
| Codex, Copilot, Grok Build | Built from their documentation. **Not tried** |

Treat a first job in an untried tool as a test: pick something small and watch
that each role writes its file. These tools change often. If one behaves
differently, edit its file in `factory/runtimes/`.

Sources: [Codex skills](https://developers.openai.com/codex/skills) and
[subagents](https://developers.openai.com/codex/subagents),
[Copilot CLI skills](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills),
[Antigravity skills](https://antigravity.google/docs/skills) and
[subagents](https://antigravity.google/docs/subagents),
[Grok Build skills](https://docs.grok.com/build/features/skills-plugins-marketplaces),
[OpenCode commands](https://opencode.ai/docs/commands/).

## Already installed repos

Update as usual, then commit `.opencode/commands/` along with the rest:

```bash
bin/foundry update /path/to/project
```

The web page's **Chat** tab is separate: it always uses the Claude API.
