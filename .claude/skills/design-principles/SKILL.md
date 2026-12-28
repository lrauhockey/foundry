---
name: design-principles
description: Durable principles for deciding how Foundry itself should change. Use when choosing an approach, reviewing a design, sizing a diff, or judging whether a proposed factory, kit, CLI, or web change belongs. Read this before /empirical-research or any non-trivial edit in this repo.
---

# Design principles

Starter draft for the owner to flesh out. These are the durable rules for
working **on Foundry**, distilled from `AGENTS.md`, `README.md`,
`FoundryDetails.md`, `kit/factory/principles/`, the playbook, and what real
runs already punished. They are not a second copy of the installed factory
principles: those eight files still govern jobs inside an installed repo.
This skill governs decisions about the product that installs that factory.

When a decision turns on one principle, name it and the choice it changed.
A principle is not a reason to widen the change.

**Owner:** rewrite, drop, or split any principle that does not match how you
want Foundry to decide. The ones marked `calibrate` are inferred from current
docs and runs, not yet confirmed by you.

## How to use

1. Read this file in full. Do not work from memory.
2. Read `AGENTS.md`. Change `kit/` (and `bin/`, `web/`, `install.sh`,
   `sync-back.sh`, `tests/`, `docs/`, `README.md`) for anything users install.
   The root `factory/`, `.claude/`, `.agents/`, and `.opencode/` copies are
   this repo's working install, except the three project-local skills named
   in `AGENTS.md`.
3. Apply every principle that fits. If two conflict, prefer the one that
   keeps a later factory able to verify its own work.
4. For a new ask, run `/empirical-research` before building.

## Product principles

### Kit is the source; the install is a copy

Users receive `kit/`. Root `factory/`, `.claude/`, `.agents/`, and
`.opencode/` never reach them. A fix that lands only in the install is lost
on the next update and never ships.

**Decide:** edit `kit/` for shipped instructions, scripts, skills, and
adapters. Edit root copies only for this repo's own factory state
(`factory/config.json`, `factory/lessons-repo.md`, `factory/backlog.md`) or
for the project-local skills listed in `AGENTS.md`.

**Anti-pattern:** patching `.claude/skills/factory/SKILL.md` at the root and
calling the bug fixed.

### One markdown brain, thin runtime adapters

The playbook, roles, lessons, principles, and assess procedure are the same
for Claude Code, Codex, Copilot, Antigravity, Grok Build, and OpenCode.
Tool-specific text lives in `kit/factory/runtimes/<tool>.md`. Both skill
folders hold identical files so it does not matter which one a tool loads.

**Decide:** a behaviour change goes in the shared markdown. A new tool gets
a runtime file and a row in the factory skill's tool table, not a forked
playbook.

**Anti-pattern:** "Claude Code can do X, so put X only in `.claude/`."

### Kit-owned travels; repo state stays

`repo-state.txt` lists what an install owns: config, lessons-repo, backlog,
metrics, and the empty case/improvement/audit keepers. Everything else under
`kit/` is the same in every repo and can be synced back. `sync-back.sh`
never copies repo state into the template.

**Decide:** a rule that should help every factory is kit-owned. A rule about
one codebase stays in that repo. A new path is either listed in
`repo-state.txt` or treated as kit-owned; do not leave it ambiguous.

**Anti-pattern:** syncing one repo's answer-key cases or metrics into `kit/`.

### The factory never pushes, and never writes conflict markers into instructions

Jobs merge locally into `base_branch`. Updates refuse while a job is running
or factory files are uncommitted. Overlapping kit and local edits wait for
`--keep` / `--take`; they are never smashed together with `<<<<<<<`.

**Decide:** any new write path (CLI, web, install, sync-back) must keep those
two properties. Instructions agents will execute are reviewed as a diff.

**Anti-pattern:** a convenience flag that force-applies an update, or a merge
that leaves conflict markers in a role file.

### Local-only control plane

`bin/foundry web` listens on this machine. The Chat tab is read-only. The
page can rewrite instructions agents will run, so host checks, the page
token, and Tailscale sign-in stay in the server, not in the browser.

**Decide:** a new web action is allowed only if it cannot be triggered from
another origin and cannot leak a key, a project path, or a tailnet name into
git. This repo is public.

**Anti-pattern:** binding the UI to `0.0.0.0`, or putting `CLAUDE_API_KEY` in
a committed file.

## Factory-loop principles

### Verify what the repo can actually check

`/assess` exists because a factory can only be as good as the tests, docs,
and standards the target repo already has. A repo with no runnable tests is
capped at 50. Visible changes need a real browser (`Browser: driven`); with
no browser the job stops rather than passing on the diff.

**Decide:** do not add a factory claim that the target repo cannot check.
Prefer making the check runnable (test, `check:` script, browser) over
adding another paragraph of reviewer instruction.

**Anti-pattern:** "the reviewer should notice" as the only defence for a
recurring miss.

### Proven findings only

A finding needs a `Run:` and its `Output:`, or an `Evidence:` path and line.
`factory/findings.py` checks the format. Nothing in a review is executed by
the factory. The builder reproduces a finding before fixing it.

**Decide:** a new reviewer, panel member, or gate must demand the same proof.
Unproven notes cannot block a merge.

**Anti-pattern:** a blocking comment that is only a hunch.

### Enforce, don't only write down

Answer-key cases record `enforced_by`: design, types, a `check:` command, a
test, or only a note. A mistake that returns while it was only a note is
"never enforced". A check may exit 3 for not applicable; that is counted,
never treated as a pass.

**Decide:** after a miss, climb the ladder. Prefer a check or a type over
another lesson sentence.

**Anti-pattern:** a third lesson that restates the same miss.

### One change on trial

Only one applied improvement is judged at a time, over three runs, by
whether the cases it targets recur. Level 3 never edits the approver, coach,
auditor, playbook, config, or answer key, and it reverts a regression. A
trim never applies on its own.

**Decide:** factory self-changes stay small, attributable, and reversible.
Do not batch unrelated prompt edits into one trial.

**Anti-pattern:** "while we are here" edits to three roles in one improvement.

### Lean prompts; trim with proof

Every agent, skill, and rule file has a word budget (install size plus 10%,
`factory/prompt-budget.json`). Growth past the budget is refused until
existing text is replaced with shorter text. A trim to a reviewer must pass
the seeded-bug test (`factory/golden-test.md`) and still survive a trial.

**Decide:** add a sentence only by removing one, or by accepting a new
budget on purpose. Measure with `python3 factory/report.py prompts`.

**Anti-pattern:** a new skill or role that restates the playbook.

### Never block on a decision a run can make

The playbook lists the only stops. The spec-writer runs an experiment
instead of asking when a command can settle the question. A job that pauses
to ask "should I continue?" is a defect.

**Decide:** if the repo, a test, or a prototype can answer it, run that.
Ask the owner only for product, schema, dependency, security, or deploy
calls, or when evidence is missing and cannot be produced here.

**Anti-pattern:** parking a technical unknown as a Question.

### Unproven is not good

The auditor never reports the factory as finished. A reviewer that found
nothing is unproven, not healthy. Follow-up after merge (`followup_days`,
default 7) asks git whether the work stood, was hand-edited, or was
reverted.

**Decide:** success needs positive evidence: a test that failed before and
passes after, a seeded bug found with proof, a metric that moved. Absence of
complaints is not a grade.

**Anti-pattern:** "five quiet reviews, so verification is good."

## Engineering principles (installed factory, applied here too)

The builder and code reviewer already apply `kit/factory/principles/`. When
changing Foundry's own scripts, apply the same eight:

| Principle | Use it when |
| --- | --- |
| Smallest change | Sizing a diff; tempted to add an option nobody asked for |
| Subtract before adding | A second path already does the same job |
| Prove it works | Before calling a change done |
| Fix root causes | A symptom survived a guard |
| Checks at the boundary | Config, files, ports, CLI input, web requests |
| Illegal states unrepresentable | A bad `job.json`, ports file, or config combo can be written |
| One owner for state | Two sessions, roles, or files write the same value |
| Test behaviour, not internals | Adding or keeping a test |

**Decide:** name the principle in the commit or PR when it changed the
design. Do not use it to refactor untouched files.

## Cross-cutting decision rules

1. **Surgical.** Match existing style. Prompt files have budgets.
2. **A new kit file ships with its neighbours.** `AGENTS.md` requires a
   `bin/foundry` sensitive-list entry if the file executes or shapes agents,
   a test in `tests/test-scripts.sh`, and a `README.md` or
   `docs/IMPROVEMENTS.md` line. Case `001` in this repo's answer key encodes
   the docs half.
3. **Stdlib for `kit/factory/` scripts.** `web/` may use its own
   requirements. Do not add a runtime dependency to the installed factory
   without an owner decision.
4. **Same check on every path.** If one entry point validates an input,
   every other entry point that takes it does too (`factory/lessons/`).
5. **Public repo.** Never commit an API key, the owner's email, a Tailscale
   sign-in, or a tailnet hostname. Scan the staged diff.
6. **Cross-tool review stays opt-in.** Code goes to another vendor only when
   config says so. A missing second tool falls back; it never skips a review.

## Owner: calibrate

- Whether these product principles should later ship in `kit/` so every
  installed factory inherits them, or stay project-local to this repo.
- Whether "unproven is not good" should become a hard merge gate in this
  repo's own factory, or stay an auditor rule.
- The 10% prompt-budget margin, the 3-run trial, and the 7-day follow-up:
  keep, or replace with numbers from more live jobs.
- How strictly "change `kit/`, never the install" applies to project-local
  skills that must live where tools actually load them.
