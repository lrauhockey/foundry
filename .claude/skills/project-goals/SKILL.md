---
name: project-goals
description: How to measure success of Foundry overall and of each major subsystem. Use when judging whether a change helped, writing acceptance criteria, running an audit, or deciding if work is done. Pair with /design-principles and /empirical-research.
---

# Project goals

Starter draft for the owner to flesh out. Success is a checkable outcome,
not a feeling that the factory is "better". Prefer signals the repo can
already produce: `tests/test-scripts.sh`, `tests/test_web.py`,
`python3 factory/report.py …`, `python3 factory/findings.py`,
`/assess` score files, `docs/GOLDEN-TEST.md`, `factory/metrics.jsonl`, and
git follow-up.

**Owner:** the numbers marked `calibrate` are proposed from current docs,
config defaults, and the first recorded runs. Replace them with the bar you
actually want. Until you do, treat them as the working bar and say so.

## Overall project

Foundry succeeds when a person can install it into a repo, assess that repo,
run a quality-gated feature loop in any supported tool, keep the factory
improving from its own mistakes, and manage several such factories from one
local control plane — without the factory pushing, leaking secrets, or
losing a repo's own learning on update.

### Overall signals

| Goal | Check | Working bar (`calibrate`) |
| --- | --- | --- |
| The template still installs and updates | `bash tests/test-scripts.sh` prints `all passed` | Required on every change to scripts, kit, install, or sync-back |
| The control plane still works | `venv/bin/python tests/test_web.py` | Required when `web/` or `bin/foundry` changed (16 tests today) |
| A fresh install is usable | `./install.sh` into a throwaway git repo; `/factory` and `/assess` skills exist; both skill folders match | Required for kit skill or adapter changes |
| Updates keep local learning | `bin/foundry update` three-way merge; no conflict markers in instructions; repo-state files untouched | Required for update/sync-back changes |
| The factory can see its own work | Target repo `/assess` score and band | Ready is 85–100; no runnable tests caps at 50 |
| Reviews catch real bugs | `docs/GOLDEN-TEST.md` / `factory/golden-test.md` | Seeded-bug part: 4/4 with proof, and quiet on a clean feature |
| Learning is attributable | One improvement on trial; 3-run recurrence; `report.py trial` | Keep a change only if targeted cases stop recurring |
| Reality after merge | `python3 factory/report.py followup` | After `followup_days` (default 7): stood as-is, not silently rewritten |
| Prompts stay lean | `python3 factory/report.py prompts` | No file over its budget unless the owner raised it |
| Public repo stays clean | Staged-diff scan | No API key, owner email, Tailscale sign-in, or tailnet hostname |

A change that improves one row by making another worse is not done. Say
which rows you ran.

### Overall anti-goals

- Shipping a kit fix only in this repo's install.
- Declaring the factory healthy because reviews were quiet.
- Growing prompt files without a trim or a conscious budget raise.
- A web or CLI path that pushes, force-updates, or writes conflict markers
  into agent instructions.

## Subsystems

### 1. Assess (`kit/factory/assess.md`, `/assess`)

**Success:** a read-only score out of 100, with evidence per area, a band,
and an ordered `UPLIFT.md` a coding agent can follow. Caps and
not-applicable UI scoring stay honest.

**Checks:** run `/assess` on a fixture or this repo; confirm
`factory/assessment/ASSESSMENT.md`, `UPLIFT.md`, `score.json`, and a new
`score-history.jsonl` line. Re-score after uplift and expect the number to
move only with evidence.

**Working bar (`calibrate`):** evidence or no points; no file in the
assessed repo changes except the assessment outputs; a repo with no runnable
tests cannot score above 50.

### 2. Install, update, adopt (`install.sh`, `bin/foundry`, `sync-back.sh`)

**Success:** missing files are copied; a second install changes nothing;
`--update` merges kit changes with local learning; `adopt` records a
pre-tracking install; `sync-back.sh` brings kit-scoped wins home and skips
repo state and `scope: repo` skills.

**Checks:** the install, second-install, `--update`, sync-back, and adopt
sections of `tests/test-scripts.sh`. For a real project:
`bin/foundry check`, `diff`, then `update`.

**Working bar (`calibrate`):** update refuses while a job is active or
factory files are dirty; overlapping files wait for the human; a removed
lesson stays removed.

### 3. Job loop (playbook, spec, build, five reviews, approve)

**Success:** a one-line request becomes a spec with checkable criteria, a
worktree build with evidence, proven reviews, and either a local merge with
ship notes or a `needs-human` stop with a reason. Parallel sessions claim
distinct job numbers and ports.

**Checks:** `factory/metrics.jsonl` (`ended`, `rounds`, `escalated`,
`unproven_findings`, `browser_unverified`); `python3 factory/findings.py`;
`python3 factory/report.py timing`; two-session claim and port tests in
`tests/test-scripts.sh`.

**Working bar (`calibrate`):** this repo's first audit saw 4 of 5 jobs merge
in one round; later live jobs elsewhere averaged about 2.4 review rounds.
Treat "most jobs merge without a human, and every CHANGES finding is
reproducible" as the bar until you set a number. UX/UI on a visible change
must record `Browser: driven` or stop.

### 4. Cross-tool review (`xreview.py`, `playbook-xreview.md`)

**Success:** a configured second tool or panel reviews read-only; the
verdict lands in the normal review file with `Reviewed by:`; a missing tool
falls back and is flagged; a review is never skipped. Off by default.

**Checks:** `tests/test-scripts.sh` xreview cases; `/factory tools`; Jobs
tab fallback mark.

**Working bar (`calibrate`):** fallback is visible in `job.json` and the UI;
an unknown role is refused without a fake activity start.

### 5. Learning: answer key, coach, auditor, improvements

**Success:** every proven miss becomes a case; recurrence climbs
`enforced_by`; the coach proposes at most one change; a trial is judged on
the cases it targeted; the auditor grades autonomy, quality, verification,
learning, coverage, and cost, never "finished", and lists open weaknesses.

**Checks:** `python3 factory/answer-key/run.sh`; `report.py trial` and
`digest`; improvement `status:` and `## Result`; latest `factory/audits/`.

**Working bar (`calibrate`):** a case that is only a note and recurs is the
first learning failure to fix. Auditor `good` needs positive evidence.
This repo's first audit graded verification `weak` and learning
`unproven` — those stay the baseline until a golden-test run and more jobs
say otherwise.

### 6. Prompt budget and trim gate

**Success:** agents do not grow without bound; a trim that weakens a
reviewer cannot land.

**Checks:** `python3 factory/report.py prompts --all`, `budget`, `reads`;
reviewer trim requires `golden: pass 4/4`.

**Working bar (`calibrate`):** margin stays 10% unless you change
`prompt-budget.json`. A new skill is counted in the weight report even
before it has a baseline.

### 7. Runtime adapters and skills

**Success:** the same playbook runs in all six tools; `/factory` and
`/assess` load; OpenCode commands point at the skill; both skill folders
stay identical for shipped skills.

**Checks:** install tests that both skill folders match and that six tools
are named; each named tool has `kit/factory/runtimes/<tool>.md`.

**Working bar:** a shipped skill or command change updates `kit/` and this
repo's install together. Project-local skills stay out of `kit/` so other
repos do not inherit Foundry-development instructions.

### 8. Web control plane (`web/`, `bin/foundry web`)

**Success:** Projects, Jobs, and Chat work on localhost (and Tailscale when
configured). Chat stays read-only. Updates from the UI use the same merge
rules as the CLI.

**Checks:** `venv/bin/python tests/test_web.py`; manual open of
`http://127.0.0.1:5190` after a UI change; confirm the server rejects a
foreign Host.

**Working bar (`calibrate`):** 16 browser tests pass; no secret in git; Chat
without a key fails closed rather than sending an empty credential.

### 9. Docs and release

**Success:** a user can install, assess, configure, run, update, and review
from `README.md` and `docs/`. A behaviour change updates the docs a reader
would open. `VERSION` bumps on a released change.

**Checks:** docs reviewer rules; answer-key case for a new `kit/factory/`
file needing a README or `docs/IMPROVEMENTS.md` line; `FoundryDetails.md`
layout matches the tree.

**Working bar:** if a command, setting, or score band changed, the README
row changed in the same diff.

### 10. This repo as its own factory

**Success:** Foundry can build Foundry. Root install version matches
`VERSION` after an intentional update. Jobs follow `AGENTS.md`: change
`kit/`, run `tests/test-scripts.sh`, keep secrets out.

**Checks:** `factory/.foundry/lock.json` version vs `VERSION`;
`factory/metrics.jsonl`; latest audit.

**Working bar (`calibrate`):** do not treat this repo's quiet security/code
reviews as proof those reviewers work here. Run the golden test on a merged
job before trusting them.

## How to use a goal in a change

1. Name the overall rows and subsystems the change can move.
2. Write the check that would fail if the goal were missed.
3. Run that check. Record the command and the output.
4. If a working-bar number is still `calibrate`, report the measurement
   anyway so the owner can set the bar from data.

## Owner: calibrate

- The live-job bars: share of first-round merges, max review rounds, max
  `needs-human` rate, max hand-edit rate after follow-up.
- Whether golden-test 4/4 is required on every release or only on reviewer
  trims.
- Whether this repo must keep its install on the same `VERSION` as `kit/`
  before new factory jobs run.
- Cost and time budgets per job (the first golden-test write-up recorded
  tool cost; there is no standing cap yet).
- Which `/assess` band this Foundry repo itself should hold.
