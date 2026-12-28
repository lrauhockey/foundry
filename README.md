# Foundry

**Build, coach, and manage self-improving software factories across your repositories.**

Foundry turns any codebase into an autonomous, quality-gated software factory—and gives you one control plane to run and evolve multiple factories at once. It starts by analyzing whether a repository is ready for factory automation, installs a complete multi-agent feature pipeline right inside the repo, and pairs it with a dedicated **Coach** process that recursively improves the factory itself after every run.

One set of plain-markdown instructions works across **Claude Code, OpenAI Codex, GitHub Copilot CLI, Google Antigravity, Grok Build, and OpenCode**—and even lets you build in one tool while reviewing in another.

---

## What Foundry Does

### 1. Analyze Repo Readiness (`/assess`)
A software factory can only verify what your repository lets it verify. Before building anything, Foundry audits your codebase (without changing a single file), scores it out of 100 across tests, UI coverage, architecture docs, coding standards, builds, and safety, and writes an ordered `UPLIFT.md` roadmap to get the repo factory-ready.

### 2. Build Your Software Factory (`/factory`)
Give Foundry a one-line feature request or a user story. It plans work, writes a testable spec, pauses only for decisions that genuinely require a human, builds in an isolated git worktree, runs five specialized reviews (**security, UX, UI, code, and docs**), and merges locally into your base branch with clear ship notes.

### 3. Recursively Self-Improve with the Coach
Most AI coding setups repeat the same mistakes from session to session. Foundry adds a **Coach** process that runs after every job:
- Turns every review finding into a permanent **answer-key** check so the verifier only gets stricter.
- Proposes targeted upgrades to the factory's own prompts, rules, skills, and agents—one change on trial at a time.
- Verifies whether each improvement actually reduces mistakes over a 3-run trial, keeping winners and reverting regressions.
- Pairs with a periodic **Auditor** that grades the factory as a whole and surfaces open weaknesses.

### 4. Manage Multiple Factories (`bin/foundry`)
Run Foundry across as many repositories as you want without losing track of what is happening where:
- **Unified Web UI (`bin/foundry web`)** to monitor every project's readiness score, active jobs, reviewer verdicts, rules on trial, and pending updates—plus a read-only Chat tab to ask questions across your projects.
- **Safe kit updates (`bin/foundry update`)** that merge upstream template improvements cleanly alongside each repo's self-learned rules.
- **Cross-factory learning (`./sync-back.sh`)** to promote battle-tested improvements learned in one repo back into the template so all of your other factories benefit.

---

## How the Loop Works

```text
  feature / story ─▶ spec ─▶ build (git worktree) ─▶ [security · ux · ui · code · docs] ─▶ approve ─▶ local merge
                       │       ▲                              │ CHANGES                        │ ESCALATE ─▶ you
                       ▼       └──────────────────────────────┘                                ▼
                   questions                                                      Coach (after every run)
                    ─▶ you                                                          ├─ adds permanent answer-key cases
                                                                                    ├─ judges the active 3-run trial
                                                                                    └─ proposes factory upgrade (L1/L2/L3)
                                                                                               │
                                                                                               ▼
                                                                               sync-back.sh / bin/foundry update
                                                                                  (share wins across factories)
```

---

## Quick Start

### 1. Install Foundry into a repository
```bash
./install.sh /path/to/your-repo      # copies missing files; safe to re-run
```

### 2. Assess repository readiness
Open your coding tool in the target repo and run:
```text
/assess                  # score the current repo
/assess <directory>      # score another repo, even before installing
```
Review `factory/assessment/ASSESSMENT.md` and, if needed, work through `factory/assessment/UPLIFT.md` before automating features.

### 3. Configure the basics
1. **Fill in `AGENTS.md`** (the installer creates a stub if neither `AGENTS.md` nor `CLAUDE.md` exists) with your fresh-checkout setup, dev server command/port, and test, build, and lint commands.
2. **Set `base_branch`** in `factory/config.json` if jobs should branch from and merge into something other than `main` (e.g., `dev`). Commit `factory/`, `.claude/`, `.agents/`, `.opencode/commands/`, and `.gitignore` (`factory/jobs/` is ignored; improvements and answer-key cases are committed).
3. **Enable browser verification** by installing `agent-browser` (Antigravity includes browser tooling built in) so UX and UI reviewers can open and inspect visible changes live.

### 4. Ship a feature & watch your factories
In your coding tool:
```text
/factory add a footer with the current year
```
From this Foundry repo, launch the multi-project Web UI:
```bash
bin/foundry web          # open http://127.0.0.1:5190
```

---

## Supported Tools

Foundry stores all instructions in plain markdown (`factory/playbook.md`, `factory/roles/`, `factory/lessons/`, `factory/runtimes/`) so improvements apply automatically across every tool:

| Tool | Build a feature | Assess a repo |
| --- | --- | --- |
| Claude Code | `/factory …` | `/assess` |
| OpenAI Codex | `$factory …` | `$assess` |
| GitHub Copilot CLI | `/factory …` | `/assess` |
| Google Antigravity | `/factory …` | `/assess` |
| Grok Build | `/factory …` | `/assess` |
| OpenCode | `/factory …` | `/assess` |

Foundry auto-detects the active runtime, or you can pin `runtime` in `factory/config.json`. Examples in this README use `/` (in Codex, use `$`). See [docs/TOOLS.md](docs/TOOLS.md) for runtime setup details.

---

## Inside the Factory Pipeline

Every job runs locally on its own branch (`factory/<job-id>`) inside an isolated git worktree and never pushes to a remote automatically.

You can run several jobs at once, one per session. Each job claims its own job number and uses its own dev server ports.

| Step | Role | What happens |
| --- | --- | --- |
| **Plan** *(optional)* | `planner` | `/factory plan <goal>` breaks a larger goal into ordered user stories and backlog entries without writing code |
| **Spec** | `spec-writer` | Writes requirements, testable acceptance criteria, and any questions only you can decide (runs quick experiments to settle technical questions itself) |
| **Questions** | You | Job pauses only if human decisions are needed (e.g., new dependencies, schema/product calls); resumes on `/factory answer` |
| **Build** | `builder` | Implements the spec in its own worktree and records verification evidence for each acceptance criterion |
| **Review** | 5 reviewers | Security, UX, UI, code, and docs (plus any added reviewers). `CHANGES` loops back to the builder up to `max_resumes` times |
| **Approve** | `approver` | Merges into `base_branch` with **ship notes** (what to restart, verify, or watch), or escalates to you with a clear reason |
| **Learn** | `coach` & `auditor` | Logs metrics, adds answer-key checks, evaluates active improvement trials, and proposes upgrades to the factory |

Jobs finish as `merged` or `needs-human` (which you resolve with `/factory approve` or `/factory rework`).

---

## How the Coach Recursively Improves Your Factory

Foundry applies a **Generator → Verifier → Coach** loop so your factory compounds in reliability over time:

| Loop Stage | How Foundry Implements It |
| --- | --- |
| **1. Generator** | `spec-writer` and `builder` plan and implement features |
| **2. Verifier** | Five specialized reviewers, `approver`, and `factory/answer-key/`—every past mistake becomes a permanent case, and cases with `check:` commands run automatically (`answer-key/run.sh`) before reviewers even start |
| **3. Coach** | Runs after every job to write new answer-key cases, evaluate the improvement currently on trial, and propose at most one new upgrade per run in `factory/improvements/` |
| **4. Auditor** | Runs every `audit_every` jobs (default `5`) or on `/factory audit`, grading autonomy, quality, verification, learning, coverage, and cost—and proposing new rules, **skills** (`factory/skills/`), or **agents** for the biggest gaps |

### Control How Autonomous the Coach Is

Set `improvement_level` in `factory/config.json`:

| Level | Who proposes changes | Who applies them |
| --- | --- | --- |
| `1` | You (`/factory improve note "…"`) | Foundry applies immediately |
| `2` *(default)* | Coach / Auditor | You (`/factory improve approve <id>`) |
| `3` | Coach / Auditor | Foundry applies automatically (never edits approver, coach, auditor, playbook, config, or answer key) and auto-reverts if a 3-run trial regresses |

Only one applied improvement is on trial at a time so every outcome traces cleanly to a single change.

### Built-In Quality Guardrails
- **Proven findings only:** Reviewer findings require reproducible command/output or exact file/line evidence (`factory/findings.py`); unproven notes cannot block a merge.
- **Enforcement ladder:** Answer-key cases escalate from notes to tests, automated `check:` scripts, types, and design constraints so recurring mistakes get structurally blocked.
- **Real browser checks:** UX and UI reviewers must open visible changes in a real browser (`Browser: driven`) rather than approving UI diffs blindly.
- **Post-merge reality check:** After `followup_days` (default `7`), Foundry checks git history to see whether merged work stood as-is, was hand-edited, or was reverted—feeding real-world outcomes back into trials.
- **Lean prompts & safe trimming:** Every role, skill, and rule file has a word budget (`factory/prompt-budget.json`). Any proposed trim to a reviewer must pass the seeded-bug test (`factory/golden-test.md`) and still survive a 3-run trial.
- **Weekly digest:** Run `/factory review` anytime for a model-free summary of recent jobs, post-merge outcomes, top recurring cases, trials in progress, prompt weight, and stale cases ready to archive.

---

## Build in One Tool, Review in Another

Using a different vendor or model to review code catches blind spots the builder missed. Configure cross-tool reviews in `factory/config.json`:

1. Install and sign in to the second tool CLI, then verify detection with `/factory tools` (and check available models with `/factory models`).
2. Route a specific reviewer—or all reviewers—to another tool and optional model (`tool:model`):
   ```json
   "reviewers": {
     "code": "antigravity:gemini-4-neon-high"
   }
   ```
   Or route every reviewer at once with `"review_tool": "antigravity"`.
3. **Run a multi-tool review panel** by passing a list—every member reviews independently and all findings count:
   ```json
   "reviewers": {
     "code": ["claude-code", "antigravity:gemini-4-neon-high"]
   }
   ```
4. **Per-role models** inside the primary tool can also be set via `role_models` (e.g., `{"builder": "opus", "reviewer-ux": "sonnet"}`).

If a configured second tool is unavailable or fails, Foundry falls back to the primary tool and flags the fallback—it never skips a review. Cross-tool review is off by default so code is only sent to vendors you explicitly enable.

---

## Managing Multiple Factories

### Web Control Plane (`bin/foundry web`)
Launch the local dashboard at `http://127.0.0.1:5190` (accessible from your phone via Tailscale):

| Tab | What it gives you |
| --- | --- |
| **Projects** | Every registered repo: factory version, `/assess` readiness score, rules on trial, and waiting updates—with interactive diff review and conflict resolution |
| **Jobs** | Live status of active jobs across repos, which tool is building or reviewing, per-reviewer verdicts, and a stage timeline |
| **Chat** | Read-only assistant that answers questions across your projects' changes, metrics, and improvements |

To enable the Chat tab (once):
```bash
cp .env.example .env      # add your CLAUDE_API_KEY=
python3 -m venv venv && venv/bin/pip install -r web/requirements.txt
```
See [docs/WEB-UI.md](docs/WEB-UI.md) for setup, API usage, and mobile access.

> A per-repo static dashboard is also included inside every installed factory: run `cd factory && python3 -m http.server 8000` and open `http://localhost:8000/dashboard.html`.

### Updating Installed Factories
Push Foundry kit updates into any repo from this checkout (or from the Web UI):
```bash
bin/foundry check  /path/to/your-repo    # preview what would change
bin/foundry diff   /path/to/your-repo    # inspect the full diff
bin/foundry update /path/to/your-repo    # apply with confirmation
```
Useful flags: `--local` (use your local checkout instead of `origin/main`), `--ref <ref>`, and `--keep <file>` / `--take <file>` to resolve overlaps cleanly without ever writing conflict markers into agent instructions. For older installs created before tracking existed, run `bin/foundry adopt /path/to/your-repo` once.

### Sharing Lessons Across Factories
Improvements start in the repo where they were learned. Pull kit-scoped wins back into Foundry and roll them out everywhere else:
```bash
./sync-back.sh /path/to/your-repo --dry-run    # inspect kit-level diffs
./sync-back.sh /path/to/your-repo              # selectively copy wins into kit/
bin/foundry update /path/to/other-repo --local # ship those wins to other repos
```
Kit-owned instructions (`playbook.md`, `roles/`, `lessons/`, `skills/`, adapters) travel between repos; repo-specific state (`config.json`, `lessons-repo.md`, backlog, metrics, answer-key cases, audits) always stays local. See [docs/MULTIPLE-PROJECTS.md](docs/MULTIPLE-PROJECTS.md) for multi-repo and team workflows.

---

## Repo Readiness Bands (`/assess`)

`/assess` writes `ASSESSMENT.md`, `UPLIFT.md`, `score.json`, and `score-history.jsonl` into `factory/assessment/` inside the target repo:

| Score | Band | Recommended Action |
| --- | --- | --- |
| **85–100** | Ready | Start building with `/factory` |
| **70–84** | Nearly ready | Run low-risk features while working through `UPLIFT.md` |
| **45–69** | Needs work | Complete the `UPLIFT.md` plan first |
| **0–44** | Not ready | Tackle uplift tasks by hand or with a single agent |

A repo with no runnable tests is capped at 50. Re-run `/assess` after uplift work to track progress over time. Scoring rubrics live in [kit/factory/assess.md](kit/factory/assess.md).

---

## Command Reference

Run inside any installed repo (use `$` instead of `/` in Codex):

```text
/assess [directory]                           Score repo readiness and generate UPLIFT.md
/factory <feature or user story>              Spec, build, review, merge, and learn
/factory plan <goal>                          Break a large goal into stories and backlog items
/factory next                                 Build the next ready item in factory/backlog.md
/factory answer <job-id> <answers>            Answer spec questions and resume the job
/factory approve <job-id>                     Merge a job waiting on human approval
/factory rework <job-id> <note>               Send a job back to the builder with feedback
/factory resume <job-id>                      Resume a job from job.json in a fresh session
/factory audit                                Grade the factory and propose structural upgrades
/factory improve                              View proposals, active trials, and recent results
/factory improve approve|reject|revert <id>   Act on a Coach/Auditor proposal
/factory improve note "<rule>"                Add a Level 1 rule immediately
/factory review [days]                        Print the weekly factory digest (default 7 days)
/factory tools                                List installed tool CLIs and reviewer routing
/factory models                               Show/change models assigned to roles
```

---

## Key Settings (`factory/config.json`)

| Key | Default | Meaning |
| --- | --- | --- |
| `runtime` | `auto` | Coding tool runtime (auto-detected unless pinned) |
| `base_branch` | `main` | Branch that jobs fork from and merge back into |
| `improvement_level` | `2` | Coach autonomy: `1` (human-led), `2` (approve proposals), `3` (autonomous with rollback) |
| `review_tool` | `same` | Tool used for all reviewers (`same` uses the primary runtime) |
| `reviewers` | *(none)* | Per-reviewer tool, `tool:model`, or panel list (e.g., `{"code": "antigravity:gemini-4-neon-high"}`) |
| `role_models` | *(none)* | Per-role model override inside the building tool (e.g., `{"builder": "opus"}`) |
| `max_resumes` | `2` | Maximum builder fix rounds after initial review |
| `audit_every` | `5` | Jobs between automatic audits (`0` disables) |
| `followup_days` | `7` | Days after merge before checking git for edits/reverts |
| `port_base` | `5100` | Starting port for per-job dev servers; a port in use is skipped (`factory/port.py`) |

---

## Documentation & Deep Dives

- **[FoundryDetails.md](FoundryDetails.md)** — Full technical reference, internal mechanics, prompt-budget and trimming rules, repository layout, and test commands.
- **[docs/WEB-UI.md](docs/WEB-UI.md)** — Web control plane setup, Chat API usage, and mobile/Tailscale access.
- **[docs/MULTIPLE-PROJECTS.md](docs/MULTIPLE-PROJECTS.md)** — Managing multiple repos, team workflows, and update/rollback safety.
- **[docs/TOOLS.md](docs/TOOLS.md)** — Runtime differences, setup notes, and cross-tool review configuration.
- **[docs/IMPROVEMENTS.md](docs/IMPROVEMENTS.md)** — Log of real-world factory improvements learned from runs.
- **[docs/GOLDEN-TEST.md](docs/GOLDEN-TEST.md)** — Repeatable seeded-bug test verifying reviewer effectiveness.
- **Project-local agent skills** (this repo only, not installed into other projects): `/design-principles`, `/project-goals`, and `/empirical-research` in `.agents/skills/` and `.claude/skills/`.

## Credits

Foundry builds on the [zazencodes software factory](https://github.com/zazencodes/zazencodes-season-3/tree/main/src/software-factory-claude-code) and implements the generator / verifier / coach loop inspired by [How To Build Self-Improving AI Agents with Claude](https://www.youtube.com/watch?v=UUg5oij7ptw). Proven findings, review panels, the enforcement ladder, principles, premise checks, minimal human blocking, and lean context discipline were inspired by [pstack](https://github.com/cursor/plugins/tree/main/pstack) by poteto (MIT), with Foundry's versions written fresh for this loop.
