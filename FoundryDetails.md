# Self-improving software factory

A feature factory for Claude Code, Codex, GitHub Copilot, Antigravity, Grok
Build and OpenCode that gets better after every feature it ships. First it
[assesses your repo](#2-assess-the-repo). Then you give it a one-line feature or
a user story. It writes a spec, asks you anything only you can decide, builds it
in its own git worktree, puts it through five reviews (security, UX, UI, code
and docs), approves it, and merges it into your local base branch (`main` by
default), with notes on how to see and ship it. Then it **learns**: each mistake from a run becomes a permanent test,
a coach proposes changes to the factory's own instructions, and an auditor
grades the factory as a whole.

What real runs have changed so far is in
[docs/IMPROVEMENTS.md](docs/IMPROVEMENTS.md). To check that its reviews catch
real problems, with a repeatable seeded-bug test and the first results, see
[docs/GOLDEN-TEST.md](docs/GOLDEN-TEST.md).

It is built on the
[zazencodes software factory](https://github.com/zazencodes/zazencodes-season-3/tree/main/src/software-factory-claude-code)
(v1: local merges, markdown backlog). The learning loop follows the
generator / verifier / coach method from
[How To Build Self-Improving AI Agents with Claude](https://www.youtube.com/watch?v=UUg5oij7ptw).

## Supported tools

| Tool | Build a feature | Assess a repo | Tried so far |
| --- | --- | --- | --- |
| Claude Code | `/factory …` | `/assess` | Real jobs |
| OpenAI Codex | `$factory …` | `$assess` | Not tried |
| GitHub Copilot CLI | `/factory …` | `/assess` | Not tried |
| Google Antigravity | `/factory …` | `/assess` | Earlier version only |
| Grok Build | `/factory …` | `/assess` | Not tried |
| OpenCode | `/factory …` | `/assess` | Commands load; no job yet |

The factory detects which tool it is in, or you can set `runtime` in
[the config](#settings). You can also **build in one tool and review in another**
([below](#build-in-one-tool-review-in-another)). Setup, differences and what has been tried are in
[docs/TOOLS.md](docs/TOOLS.md). The examples below use `/`; in Codex, type `$`.

## How a job runs

| Step | Who | What happens |
| --- | --- | --- |
| Plan (optional) | `planner` | `/factory plan <goal>` splits a big goal into ordered user stories and backlog lines. Nothing is built |
| Spec | `spec-writer` | Writes requirements, testable acceptance criteria and any questions for you |
| Questions | you | Only when there are some: the job pauses until `/factory answer` |
| Build | `builder` | Builds on `factory/<job-id>` in its own worktree and records evidence for each criterion |
| Review | five reviewers | Security, UX, UI, code and docs, plus any reviewer the factory has added. `CHANGES` sends it back to the builder, at most `max_resumes` times. Delete `factory/roles/reviewer-docs.md` to turn the docs review off |
| Approve | `approver` | Merges, or escalates to you with the reason. A merge comes with **ship notes**: what to restart, what to open, how this repo promotes, what to watch |
| Learn | `coach`, sometimes `auditor` | Records metrics, writes answer-key cases, judges the change on trial, proposes changes |

A job ends `merged` or `needs-human`. For the second, use `/factory approve` or
`/factory rework`.

## Build in one tool, review in another

A reviewer from a different vendor has different blind spots than the tool that
built the code. Say Claude Code builds and Antigravity reviews the code:

1. **Install the second tool** and sign in to it once by hand (run `agy`, log in,
   quit). It needs its own account.
2. **Check it is found.** In the repo, run `/factory tools`. It lists the tool
   programs on your `PATH` and which review pairs would work.
3. **Choose who reviews what** in `factory/config.json` (in the repo the factory
   is installed in):

   ```json
   "reviewers": { "code": "antigravity" }
   ```

   `code` is the reviewer's short name; the others are `security`, `ux`, `ui` and `docs`.
   To send all of them, use `"review_tool": "antigravity"` instead.
4. **Run `/factory` as usual**, in the building tool. When the code review
   comes, the factory runs `agy` in the job's worktree, read-only, and saves its
   answer as the normal review file with a `Reviewed by:` line.
5. **Watch it.** The web page's **Jobs** tab shows which tool built, which
   reviewed, each verdict, and a warning mark if a review fell back.

**Choose the reviewing model.** Add it after the tool name, as `tool:model`:

```json
"reviewers": { "code": "antigravity:gemini-4-neon-high" }
```

Run `/factory models` to see what each installed tool offers (Antigravity lists
its own; for Claude Code, Codex and OpenCode you name one, such as `sonnet`).
With no model the tool uses its own default. Grok and Copilot have no model flag
we have checked, so a model there fails and the reviewer falls back.

**Use a panel.** Give a reviewer a list and every tool in it reviews the same
change alone, and all their reviews count:

```json
"reviewers": { "code": ["claude-code", "antigravity:gemini-4-neon-high"] }
```

A finding two tools raise independently is strong evidence. A panel costs one
review per member, and the code goes to every vendor in it.

**Models for the other roles.** `role_models` sets a model for a role that runs
in the building tool, such as `{"builder": "opus", "reviewer-ux": "sonnet"}`. Only
Claude Code can honour it; other tools use the session's model.

If the other tool isn't installed or fails, that reviewer runs in the building
tool instead and the factory tells you; it never skips a review.

The code under review goes to the second tool's vendor, so it is off by default.
More detail, requirements and what has been tested:
[docs/TOOLS.md](docs/TOOLS.md#review-in-a-different-tool).

## How it improves itself

The video's four steps, applied to the factory:

| Step | In the factory |
| --- | --- |
| **1. Generator** does the task | `spec-writer` and `builder` |
| **2. Verifier** grades it against an **answer key** | five reviewers and the `approver`, plus `factory/answer-key/`: every past mistake is a case they must check, and cases with a `check:` command run automatically (`answer-key/run.sh`) |
| **3. Coach** proposes changes, one on trial at a time | `coach` runs after every run. It writes new answer-key cases, judges the applied improvement (kept if the mistakes it targets stop recurring), and proposes at most one new change per run in `factory/improvements/` |
| **4. Pick your level** | `improvement_level` in `factory/config.json` |

| Level | Who suggests | Who applies |
| --- | --- | --- |
| 1 | you: `/factory improve note "…"` | the factory, straight away |
| 2 (default) | the coach | you: `/factory improve approve <id>` |
| 3 | the coach | the factory, automatically. It never touches the approver, coach, auditor, playbook, config or answer key, and it reverts a change that fails its 3-run trial |

Proposals queue up, but only one applied change is on trial at a time, so each
result traces to one change (a level 1 note is applied regardless). Reviewers tag
each finding with the answer-key case it repeats, and the trial passes if the
targeted cases don't recur over 3 runs.

At every level, mistakes become answer-key cases automatically. The verifier
only gets stricter.

Three habits keep that honest:

- **Proven findings only.** A reviewer's finding needs a `Run:` and the
  `Output:` it printed, or an `Evidence:` path and line. One with neither is a
  note and can't block. The builder reproduces a finding before fixing it, and
  says so when it can't. `factory/findings.py` checks the format; nothing in a
  review is ever run by the factory.
- **Enforce, don't just write down.** Each case records how the mistake is
  stopped (`enforced_by`: design, types, a `check:` command, a test, or only a
  note), strongest first. A mistake that comes back while it was only a note is
  reported as never enforced, and the coach writes a stronger case. A check
  can exit 3 for "not applicable" (the code it guards is not on the base branch
  yet); that is counted and shown, never as a pass.
- **Principles.** `factory/principles/` holds eight short rules (smallest change,
  prove it works, fix root causes, and so on) that the builder applies and the
  code reviewer checks.
- **Look at the page.** The UX and UI reviewers must open a visible change
  themselves and write `Browser: driven`. With no browser they write
  `unavailable` and the job stops for you, instead of passing on the diff.

- **Question the premise.** If a finding survives a fix, the builder doesn't try
  a third guess: it writes a `## Premise check` (what it assumed, an experiment
  that tests it, the result) and fixes the cause that points to.
- **Never block on you.** The playbook lists the only places a job stops: a
  question only you can answer, a failed step, a block or escalation, a reviewer
  that fails twice or has no browser, and an improvement waiting for approval.
  Anything else takes the recommended path and says which.
- **Learn from what you did afterwards.** A week after a merge, Foundry looks at
  git: was the job used as it was, edited by hand, or reverted? That is recorded
  per job. Reviewers can pass a change you then rewrite; this catches it. Every
  applied improvement shows how many of its 3 trial runs are in, with rounds,
  reworks and hand edits before and after (`/factory improve`).
- **Weekly review.** `/factory review` prints one short digest: jobs, what
  happened after merge, what each reviewer found, the case that came back most,
  improvements kept, reverted or in trial, at most 3 proposed changes as an old
  line and a new line, and answer-key cases nobody has needed in 10 runs, which
  you can archive (moved aside, never deleted). It needs no model. Foundry never
  runs it on a timer; use `/schedule` or a cron job if you want one.
- **Spend review time only where it can find something.** Before reviewers run, the
  answer key's checks run on the branch (no model); a failure goes straight back to the
  builder. Later rounds run again only the reviewers that asked for changes or whose
  area changed (`factory/scope.py`, from git alone), and the approver is told which were
  not run. After a merge you get the result first and the coach runs in the background
  (Claude Code). `python3 factory/report.py timing` shows minutes per stage.
- **Sessions never share a job number or a port.** A job number is taken by creating
  `factory/jobs/.claim-<NNN>`, which fails if any session already took it, whatever
  its job name. Before a dev server starts, `factory/port.py` skips a port in use and
  records the choice in `ports.json`; it stays inside the job's own block of ten.
- **Keep the agents and skills lean.** Every agent, skill and rule file has a word
  budget (its size at install plus 10%, in `factory/prompt-budget.json`). An
  improvement that would push a file past its budget is refused until it replaces
  existing text with shorter text, so the factory can't grow without being cleaned.
  `python3 factory/report.py prompts` shows each file's size and growth, stale
  references, lines that name one job or case, and sentences repeated across files;
  `/factory review` carries a short **Prompt weight** summary, including how many
  words each role is told to read per run (`report.py reads`). `foundry update`
  starts the budget again from the new sizes.
- **Trim, with proof.** Each audit may propose one cut (`kind: trim`) for the file
  that is over budget, grown most, or read by the heaviest role. The auditor must
  search this repo's own records before cutting a rule, and lists each cut with its
  reason. A trim to a reviewer is refused until the seeded-bug test has passed on
  the trimmed file (`factory/golden-test.md`, recorded as `golden: pass 4/4`). Any
  trim is judged over 3 runs and reverted if rounds, escalations, recurred cases
  or hand edits got worse. A trim never applies on its own, even at level 3. The
  coach and the auditor read answer-key cases by symptom line, not in full.
- **Keep the context small.** The orchestrator reads only what it must, and
  `/factory resume <job-id>` continues a job from `job.json` in a new session. The
  rarely used playbook parts (second-tool reviewers, improvements) load only
  when needed.

The spec-writer also runs a quick experiment instead of asking you, when a run
can settle the question.

```
feature → spec → build → [security · ux · ui · code · docs] → approve → merge
            │      ▲              │ CHANGES                         │ ESCALATE → you
            ▼      └──────────────┘                                 ▼
        questions                                        run ends: metrics → coach
        → you                                              ├─ answer-key cases (always)
                                                           ├─ judge the change on trial
                                                           └─ a proposal → level 1/2/3
```

## It audits itself

The coach learns from one job's mistakes. The `auditor` judges the factory: it
runs every `audit_every` runs (default 5), or on `/factory audit`, grades
autonomy, quality, verification, learning, coverage and cost, and lists at least
three open weaknesses. It never reports the factory as finished: an area without
positive evidence is `unproven`.

For the worst gaps it proposes a rule, a new **skill**
(`factory/skills/<name>.md`, read by the roles it names) or a new **agent** (an
extra reviewer, or an adviser that runs before the build). These are
improvements like any other: you approve them at level 2, level 3 adds them
itself, and each goes on trial. The dashboard shows the open weaknesses from the
last audit.

## One set of prompts

All instructions live in plain markdown that every tool reads:

- `factory/playbook.md`: the orchestrator's procedure.
- `factory/roles/<role>.md`: one file per role, nine to start with.
- `factory/lessons/`: learned rules for any repo, one file each.
- `factory/lessons-repo.md`: learned rules for this repo.
- `factory/runtimes/<tool>.md`: the little that differs between tools.

When the coach improves a role, every tool picks up the change on its next run,
and each run records its `runtime`, so the coach can tell which tool struggles
where.

## Getting started

### 1. Install into your repo

```bash
./install.sh /path/to/your-repo        # copies missing files; safe to re-run
```

### 2. Assess the repo

Do this before building anything: the factory can only check what the repo lets
it check. Start your coding tool in the repo and run:

```
/assess                  score this repo
/assess <directory>      score another one, even without the factory installed
```

It reads the repo, runs its tests if you allow it, and scores it out of 100 on
unit tests, UI (Playwright) tests, characterization tests, architecture
documentation, coding standards, user stories, infrastructure and diagrams, a
reproducible build and safety. It asks a few questions it can't settle from the
files (does it have a UI, what is out of scope, may it run the tests), and never
changes your code. It writes to `factory/assessment/` in the assessed repo:

- `ASSESSMENT.md`: the report, with the score and band at the top
  (`FACTORY READINESS: 62 / 100 — Needs work`), the evidence for each area and
  the gaps.
- `UPLIFT.md`: ordered tasks to bring the repo up to standard (tests first, then
  docs, standards and stories). In a new session, ask your coding tool to follow
  it.
- `score.json` and `score-history.jsonl`: the score now, and over time.

| Score | Band | What to do |
| --- | --- | --- |
| 85–100 | Ready | Build |
| 70–84 | Nearly ready | Start with low-risk features while you work the uplift plan |
| 45–69 | Needs work | Work the uplift plan first |
| 0–44 | Not ready | Work the uplift plan by hand or with a single agent |

A repo with no runnable tests can't score above 50. The tables and caps are in
[kit/factory/assess.md](kit/factory/assess.md). Run `/assess` again after uplift
work to see the change.

### 3. Set up the factory

1. Fill in `AGENTS.md`. The installer writes a stub if you have neither
   AGENTS.md nor CLAUDE.md. List the fresh-checkout setup, the dev server
   command (with a port), and the test, build and lint commands. The factory
   has nothing repo-specific of its own.
2. Set `base_branch` in `factory/config.json` if jobs shouldn't start from and
   merge into `main`. For example, use `dev` in a repo where a promote script
   moves `dev` to prod. Commit `factory/`, `.claude/`, `.agents/`,
   `.opencode/commands/` and `.gitignore` on that branch. Only `factory/jobs/`
   is ignored. Improvements and answer-key cases are committed.
3. Install `agent-browser` for the browser checks (Antigravity has one built
   in). The UX and UI reviewers must open the page themselves. If a change is
   visible and they have no browser, the job stops and asks you: install one,
   or approve without the check, which is recorded as unverified.

### 4. Build a feature

```
/factory add a footer with the current year
```

All the commands are under [Use](#use).

## The web interface

```bash
bin/foundry web                 # then open http://127.0.0.1:5190
```

| Tab | Does |
| --- | --- |
| **Projects** | Every project on your list: factory version, assess score, rules on trial and waiting updates. Review a diff, settle conflicts and apply it |
| **Jobs** | Which tool is doing what in each job right now, each reviewer's verdict and tool, and a timeline. Updates every few seconds |
| **Chat** | Answers questions about your projects' changes and improvements, picking a Claude model to suit each one. It only reads |

It runs on your machine, and on your phone through Tailscale. The Chat tab needs
a Claude API key and the SDK, once:

```bash
cp .env.example .env      # then put your key after CLAUDE_API_KEY=
python3 -m venv venv && venv/bin/pip install -r web/requirements.txt
```

What the chat sends to the API and what it costs, phone setup and
troubleshooting are in [docs/WEB-UI.md](docs/WEB-UI.md).

## Update an installed repo

Use the [web interface](#the-web-interface) or the commands below. For what
accepting an update means, how to undo one, several projects and teams, see
[docs/MULTIPLE-PROJECTS.md](docs/MULTIPLE-PROJECTS.md).

Run these from this repo. `check` fetches the GitHub master (`origin/main`) and
says what would change:

```bash
bin/foundry check  /path/to/your-repo     # what an update would change
bin/foundry diff   /path/to/your-repo     # the same, as a diff
bin/foundry update /path/to/your-repo     # apply it; asks first
```

| Option | Meaning |
| --- | --- |
| `--local` | Take the files in this checkout instead of the GitHub master |
| `--ref <ref>` | Take the kit at any other branch, tag or commit |
| `--keep <file>` / `--take <file>` | Settle a conflict with your version, or the kit's |

An update merges the kit's changes with the ones your factory made to itself.
If they overlap, nothing is changed until you settle each file; no conflict
markers are ever written into instructions. A lesson you removed stays removed.
It refuses while a job is running or factory files are uncommitted, and warns
when a rule is on trial. Updates are instructions your agents will execute, so
read the diff; files that change gates or tools are marked.

Afterwards commit `factory/`, `.claude/`, `.agents/` and `.opencode/commands/`, and start a new session
so new agents load. Teammates get the update with an ordinary `git pull`.

`factory/.foundry/` records what was installed; commit it. A repo installed
before this existed needs it once:

```bash
bin/foundry adopt /path/to/your-repo
```

`adopt` matches the repo's files against this repo's history, so use a full
clone. An old `factory/lessons.md` is split into `factory/lessons/` by the first
update, keeping your own rules.

## Settings

`factory/config.json` in each repo:

| Key | Default | Meaning |
| --- | --- | --- |
| `runtime` | `auto` | Which coding tool is running; [detected](docs/TOOLS.md) unless you set it |
| `review_tool` | `same` | The tool every reviewer runs in; `same` is the tool running the job |
| `reviewers` | none | Per-reviewer tool, with an optional model or a list for a panel, such as `{"code": "antigravity:gemini-4-neon-high"}`; see [above](#build-in-one-tool-review-in-another) |
| `role_models` | none | A model per role that runs in the building tool, such as `{"builder": "opus"}` (Claude Code only) |
| `base_branch` | `main` | Where jobs start from and merge into |
| `improvement_level` | `2` | Who applies the factory's changes to itself (see above) |
| `followup_days` | `7` | Days after a merge before Foundry checks whether people edited or reverted it |
| `max_resumes` | `2` | Extra build rounds a run gets after the first review |
| `audit_every` | `5` | Runs between audits; `0` turns them off |
| `port_base` | `5100` | First port for the dev servers of jobs; one in use is skipped within the job's block (`factory/port.py`) |

## Use

In any [supported tool](#supported-tools), from the repo root:

```
/assess [directory]                             score how ready a repo is
/factory add a footer with the current year     build one feature
/factory plan <goal>                            split a big goal into stories and backlog lines
/factory next                                   build the next ready item in factory/backlog.md
                                                (user stories live in factory/stories/)
/factory answer <job-id> <answers>              answer the spec's questions; the job continues
/factory approve <job-id>                       merge a job that is waiting for you
/factory rework <job-id> <note>                 send it back with your note
/factory resume <job-id>                        continue a job from where job.json says it is
/factory audit                                  grade the factory itself and propose changes
/factory improve                                list proposals, recent results and trials in progress
/factory review [days]                          weekly digest: what happened, what to change (default 7 days)
/factory improve approve|reject|revert <id>
/factory improve note "reviewers must check dark mode"
/factory tools                                  which tool CLIs are installed; who reviews what
/factory models                                 which model each role uses; change it on request
```

Before building, a job pauses if the spec needs something only you can decide: a
new dependency, a schema change, a product question and the like. What you
approve there, the approver doesn't stop for again.

The orchestrator never pushes. Merges, learning commits (`factory: learn from
<job>`) and improvement commits (`factory: improvement <id>`) all stay on your
local base branch.

To watch it, run `cd factory && python3 -m http.server 8000` and open
<http://localhost:8000/dashboard.html>. You get the job board plus an
Improvements and Learning panel: open weaknesses from the last audit,
answer-key cases, runs, average rounds, and what's awaiting you.

## Keeping the template current

Improvements land in the repo where they were learned. To share them:

```bash
./sync-back.sh /path/to/your-repo --dry-run   # what differs, and which improvement changed it
./sync-back.sh /path/to/your-repo             # review each diff, copy the ones you want
bin/foundry update /path/to/other-repo --local  # push template changes into another repo
```

`sync-back.sh` skips a file that is only behind the template, and leaves one
that changed on both sides for you to merge by hand.

Kit-owned files (roles, playbook, `lessons/`, adapters, dashboard, `run.sh`)
move between repos. Repo state never does: config, `lessons-repo.md`, backlog,
metrics, answer-key cases, audits and improvement records (see `repo-state.txt`).
Added lessons, agents and skills come back when their improvement is `scope: kit`.
Skip diffs from improvements marked `scope: repo`. Then note what came back, and
why, in `docs/IMPROVEMENTS.md`.

## Layout

```
install.sh, sync-back.sh, bin/foundry, web/, VERSION, repo-state.txt, tests/test-scripts.sh
docs/IMPROVEMENTS.md, docs/MULTIPLE-PROJECTS.md, docs/WEB-UI.md, docs/TOOLS.md, docs/GOLDEN-TEST.md
kit/
  factory/   playbook.md  roles/  lessons/  lessons-repo.md  config.json
             answer-key/{run.sh,cases/}  improvements/  metrics.jsonl
             skills/  audits/  runtimes/  xreview.py  activity.py  findings.py  scope.py  port.py  report.py
             prompt-budget.json
             principles/  playbook-xreview.md  playbook-improve.md
             backlog.md  dashboard.html  assess.md
  .claude/   skills/{factory,assess}/SKILL.md  agents/*.md
  .agents/   skills/{factory,assess}/SKILL.md
  .opencode/ commands/{factory,assess}.md
```

This repo also keeps three project-local skills, not copied into `kit/`:
`.agents/skills/` and `.claude/skills/` each hold `design-principles`,
`project-goals` and `empirical-research`; `.opencode/commands/` has the
matching commands.

Run `tests/test-scripts.sh` after changing the scripts, and the browser tests
after changing `web/` or `bin/foundry`:

```bash
python3 -m venv venv && source venv/bin/activate    # once
pip install -r tests/requirements.txt && playwright install chromium
python3 tests/test_web.py
```

## Credits

Proven findings, review panels, the enforcement ladder, the principles, the
premise check, never blocking on the human and keeping the context small were
inspired by [pstack](https://github.com/cursor/plugins/tree/main/pstack) by
poteto (MIT), and by poteto's published rules. Foundry's versions are written
fresh for this loop. The docs reviewer, the planner and the ship notes came from
comparing Foundry with a published builder-team workflow.
