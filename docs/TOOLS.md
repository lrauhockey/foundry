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

- **No browser stops the job.** The UX and UI reviewers must open a visible
  change themselves and write `Browser: driven`. With no browser they write
  `unavailable`, and the job pauses for you: install `agent-browser` (or use a
  tool that has a browser), or approve without the check, which is recorded as
  `browser_unverified`. Where the table says "none", this applies.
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

## Review in a different tool

One tool can build while another reviews. The reviewers' independence is the
point: a model from a different vendor has different blind spots, so a bug the
builder's tool talked itself past is more likely to be caught.

**Setting it up, step by step.**

1. Install the second tool and sign in to it once by hand (for Antigravity, run
   `agy`, log in, quit). It uses its own account.
2. In the repo, run `/factory tools` to check it is found on your `PATH`.
3. Set who reviews what in `factory/config.json`, as below.
4. Run `/factory` as usual in the building tool. The Jobs tab on the web page
   shows which tool built, which reviewed, and each verdict.

Set it in `factory/config.json`:

```json
"review_tool": "same",
"reviewers": { "code": "antigravity" }
```

| Key | Meaning |
| --- | --- |
| `review_tool` | The tool for every reviewer. `same` (default) is the tool running the job |
| `reviewers` | Per reviewer, by short name (`security`, `ux`, `ui`, `code`, `docs`, or one the factory added). Wins over `review_tool` |

Tool names are the same as for `runtime`. A reviewer not listed runs in the
building tool. The commonest setup is the one above: build in Claude Code, have
Antigravity review the code.

**Which model?** Add it after the tool name: `"antigravity:gemini-4-neon-high"`.
Without one the tool uses its own default. `/factory models` (or
`python3 factory/xreview.py models`) lists what each installed tool offers:
Antigravity lists its own with `agy models`, and for the others you name a model
the tool accepts. The flag each tool takes, from its help:

| Tool | Model flag | Checked as a reviewer |
| --- | --- | --- |
| Antigravity | `--model` | Yes, with a model named (December 2026) |
| Claude Code | `--model` | Not as a reviewer; `claude -p --model sonnet` answers |
| Codex, OpenCode | `-m` | Not tried |
| Grok, Copilot | none we have checked | A model here fails, so the reviewer falls back |

**A panel.** Give a reviewer a list and every tool in it reviews the same
change, alone:

```json
"reviewers": { "code": ["claude-code", "antigravity:gemini-4-neon-high"] }
```

The member in the building tool writes `review-code.md`; the others write
`review-code-<tool>.md`. Each member has its own entry in `job.json` and on the
Jobs tab (`code`, `code@antigravity`). A reviewer is `CHANGES` if any member
is, and the builder reads every file. A finding two members raise independently
is the strongest evidence. A panel costs a review per member, and the code goes
to each vendor in it. A member that fails falls back to the building tool and
you are told.

**Models for the other roles.** `role_models` maps a role to a model:
`{"builder": "opus", "reviewer-ux": "sonnet"}`. Only Claude Code can honour it,
by passing the model when it starts that subagent; other tools ignore it and
tell you. Without an entry a role uses the model in `.claude/agents/<role>.md`
in Claude Code and the session's model elsewhere.

**Proof.** Each finding in a review needs a `Run:` and `Output:`, or an
`Evidence:` path and line; `factory/findings.py` checks the format and the
orchestrator sends unproven findings back once. This matters most across tools,
where a reviewer you didn't build around may flag things that aren't real. The
factory never runs the commands a review names.

**How it works.** For such a reviewer the orchestrator runs
`factory/xreview.py`, which starts the other tool's one-shot command in the job's
worktree, gives it the reviewer's role file, and saves what it prints as the
usual `round-N/review-code.md` with a `Reviewed by:` line added. The rest of
the job doesn't change: `CHANGES` still sends it back to the builder.

**Read-only.** A reviewer must not edit the code. Each tool is started with its
own read-only settings (Antigravity: plan mode, with commands allowed so it can
run your tests; Claude Code: no edit tools), and afterwards the worktree is
checked. A review from a tool that changed anything is thrown away. Python and
pytest cache folders that running your tests leaves behind don't count.

**If it fails**, the factory does not skip or pass the review. It runs that
reviewer in the building tool instead, says so in one line, and records it:
`review_fallbacks` in `job.json`, a `fallback` line in the job's activity log,
and a warning mark on the Jobs tab. Failures include: the CLI isn't
installed, isn't signed in, takes longer than 15 minutes
(`FOUNDRY_XREVIEW_TIMEOUT` seconds to change it), gives no verdict, or changes the
worktree.

**What you need.** The other tool's command-line program on your `PATH` and
signed in once by hand:

| Tool | Command used | Checked |
| --- | --- | --- |
| Antigravity | `agy -p … --mode plan` | Yes, December 2026 (agy 1.5.27) |
| Claude Code | `claude -p … --allowedTools … --disallowedTools Edit,Write` | Command line from its help; not run as a reviewer |
| Codex | `codex exec -s workspace-write` | Not tried |
| Grok Build | `grok -p` | Not tried |
| Copilot CLI | `copilot -p --allow-tool=…` | Not tried |
| OpenCode | `opencode run` | Not tried |

Run `/factory tools` to see which are installed on this machine. If a tool's
command changes, edit its line in `factory/xreview.py`.

**Things to know.**

- The reviewer reads your diff and files, so with a second tool that code goes
  to a second vendor, on a second account and bill. That's why it is off by
  default.
- The reviewer runs your tests and the answer key in the worktree.
- Only reviewers can run elsewhere. The builder, spec writer, approver and
  coach run in the tool you started the job in.
- Antigravity's headless mode is new. If it stops answering in a script, the
  fallback keeps the job moving; check `agy -p "say OK"` in a terminal.

### Watching it

The web page has a **Jobs** tab: for each project, each job's stage, which tool
built it, which tool is running which role right now, each reviewer's verdict
and tool, fallbacks, and a timeline. It reads
`factory/jobs/<job>/activity.jsonl`, which the orchestrator and `xreview.py`
append to, so it also works for jobs that run in one tool. See
[WEB-UI.md](WEB-UI.md).

## What has been tried

| Tool | Status, December 2026 |
| --- | --- |
| Claude Code | Used for real jobs. This tool detection was checked with `/factory improve` |
| OpenCode 1.1.26 | The skills and commands load. No job run yet |
| Antigravity | Ran roles in turn before. Subagent support is new and untried. As a reviewer from another tool (`agy -p`): tried, see above |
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
