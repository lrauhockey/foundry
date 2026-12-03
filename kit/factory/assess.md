# Assess: how ready is a repo to be coded by the factory?

The procedure and scoring for `/assess [directory]`. You read a repo, measure
what it has, score it out of 100 and write two documents: a **report** for the
people, and an **uplift plan** a coding agent can work through to bring the repo
up to standard. You never change the assessed repo's code.

The factory can only be as good as the repo lets its reviewers check. Tests,
documented behaviour and written standards are what turn "the builder says it
works" into something that can be verified.

## Steps

1. **Pick the target.** The directory in the command, else the current one. Use
   its git root. Note the branch, the last commit date and whether the tree is
   clean. Read-only commands only, apart from the three files you write.
2. **Ask before guessing.** Use at most one round of questions (AskUserQuestion),
   only for what you can't settle from the files:
   - Does it have a user interface? (If unsure after looking: ask.)
   - Which folders are out of scope (vendored code, generated code, data)?
   - Are you allowed to run the test suite and install dependencies? If the
     user says no, score tests from the files alone and say so in the report.
   - Which of its stories or requirements, if any, live outside the repo (a
     tracker, a document) and where?
   If the user isn't there to answer (a headless run), pick the cautious
   assumption and list it under **Assumptions** in the report. Cautious means:
   it has a UI if you find templates, pages or a front-end folder; vendored,
   generated, virtualenv and data folders are out of scope; you may run the
   tests but not install anything.
3. **Measure.** Gather the evidence listed under each area below. Count things;
   don't estimate by feel. Run the test command if allowed, with a time limit (use `timeout` or
   `gtimeout` if present, else the tool's own timeout; macOS has neither by default),
   and record pass, fail, count and time. Run coverage only if it is already
   configured. Never install a global tool or edit the repo to make something
   run.
4. **Score** each area 0–4 from the table, with the evidence that earned it.
   `points = weight × level ÷ 4`, rounded to one decimal; the total is the sum
   of the unrounded points, rounded once to a whole number. A level needs **all**
   of its conditions; when in doubt, take the lower one.
5. **Apply the caps**, then the band.
6. **Write** the three files, then print the score block (see Output).

## Areas

Where a level needs CI and the repo has none (no `.github/workflows`, `.gitlab-ci.yml`
or similar), that level is out of reach: the area tops out one level lower.
Evidence for a level must be something you saw or ran. "Looks tested" is level 0.

### 1. Unit tests — weight 20

| Level | Condition |
| --- | --- |
| 0 | No tests, or none that run |
| 1 | Tests exist but fail, or cover a small corner (under ~10% of source files have a test) |
| 2 | They run and pass; a test file exists for roughly a third of the modules, or coverage is under 40% |
| 3 | Pass; most modules with logic have tests; business rules, error paths and edge cases appear in them; or coverage is 40–70% |
| 4 | As 3 with coverage over 70% (or every module with logic tested), fast (under 5 minutes), run on every push in CI, and no skipped or flaky tests |

Count modules, not files: leave out `__init__.py`, one-off scripts, fakes and
test helpers. "No flaky tests" means none you saw fail and pass; you don't need
to repeat runs, but say you didn't. Look for: the test command, framework, test
file count against source module count, skipped tests (`skip`, `xfail`, `.only`), mocks of what should be real,
assertions that assert nothing.

### 2. UI tests (Playwright or equivalent) — weight 15

If the repo has no UI, mark it **not applicable** and multiply every other area's points by
`100 ÷ 85` so the score is still out of 100. Show this in the report.

| Level | Condition |
| --- | --- |
| 0 | UI, but no browser tests |
| 1 | A browser test tool is installed or configured, with a few smoke tests |
| 2 | Tests cover the main page or flow, run headless from one command |
| 3 | Tests cover each main user journey and the important errors; stable selectors (roles, test ids); screenshots or traces kept on failure |
| 4 | As 3, plus runs in CI, covers each user story, and includes responsive or accessibility checks |

Look for `playwright.config.*`, `cypress`, `e2e/`, `tests/e2e`, a start command
the tests use, whether the tests start the app themselves.

### 3. Characterization tests — weight 15

These pin down what the code **does today**, so a change that alters behaviour
shows up, even where the behaviour was never specified. They matter most for old
or untested code, where unit tests can't say what is right.

| Level | Condition |
| --- | --- |
| 0 | None: nothing records current behaviour, and no way to tell what a change broke |
| 1 | A few snapshot or golden-file tests, or a handful of recorded API responses |
| 2 | The main entry points (routes, commands, public functions) have recorded input and output |
| 3 | Most entry points, plus data transformations, reports and generated files, with the expected output kept in the repo and a documented way to update it deliberately |
| 4 | As 3, they run in CI, are kept apart from the unit tests, and cover the riskiest legacy areas the architecture document names |

Recorded responses of **outside** services used as test input are fixtures, not
characterization: they earn level 1 at most. Only recorded output of this app's
own entry points counts for 2 and up. Look for `snapshots/`, `golden`, `fixtures/`, `__snapshots__`, `approvals`,
`vcr`/cassettes, `.snap`, and tests whose names say "behaves as before" or
"regression". For a repo with no such tests, name the five riskiest entry points
for the uplift plan.

### 4. Architecture documentation — weight 10

| Level | Condition |
| --- | --- |
| 0 | None, or only a README that says what the app is |
| 1 | README names the stack and the main folders |
| 2 | A document explains the components, how they talk to each other, where data lives and how a request flows |
| 3 | As 2, plus the key decisions and why, the external services, and where the sharp edges are; matches the code (you spot-checked at least five claims) |
| 4 | As 3, with diagrams (see area 7), an owner, and a date or version no older than the last big change |

Spot-check: pick five statements and find them in the code. Documentation that is wrong misleads
worse than none, so cap this area at level 1 if two of five are wrong.

### 5. Coding standards — weight 10

| Level | Condition |
| --- | --- |
| 0 | Nothing written, no linter or formatter |
| 1 | A linter or formatter config only |
| 2 | An `AGENTS.md` or `CLAUDE.md` or `CONTRIBUTING.md` with commands: setup, test, build, lint |
| 3 | As 2, plus at least four of: naming, layout, error handling, logging, security, UI rules, what to avoid |
| 4 | As 3, enforced: lint, format and type-check run in CI or a hook, and a sample of 10 recent files follows the written rules |

The factory's roles read `AGENTS.md` (or `CLAUDE.md`) first, so this file is what
every role holds the work to.

### 6. User stories and requirements — weight 10

| Level | Condition |
| --- | --- |
| 0 | None; what the app should do exists only in the code |
| 1 | A feature list or issue list, not testable |
| 2 | Stories or requirements for the main features, in the repo or linked |
| 3 | Stories with acceptance criteria a test could check, grouped by feature, with their order and dependencies |
| 4 | As 3, each story traced to its tests, and stories exist for the current behaviour (not only the plans) |

If there are none, the uplift plan lists the stories to **reconstruct from the
code**, one per route, screen or command, marked as inferred.

### 7. Infrastructure and diagrams — weight 5

Look for: deployment files (Dockerfile, compose, Terraform, Helm, CI config),
environment variables listed with what each is for, and diagrams (Mermaid, PlantUML,
draw.io, images).

| Level | Condition |
| --- | --- |
| 0 | Nothing says how it is deployed or what it connects to |
| 1 | Deployment files exist, undescribed |
| 2 | Deployment described, every environment variable the config reads is in the example file or docs (check the config file against it) |
| 3 | As 2, plus at least two of these diagrams: system context, components, data model, deployment, main sequence |
| 4 | All five, kept as text (Mermaid or similar) next to the code, and current |

### 8. Reproducible build and validation — weight 10

Can a new checkout be set up and checked by a machine, with no person?

| Level | Condition |
| --- | --- |
| 0 | Not stated or doesn't work |
| 1 | Setup works with manual steps |
| 2 | One documented command each to set up, run, test and build; works from a clean clone (you tried, or reasoned it through from lock files and scripts) |
| 3 | As 2, dependencies locked (a lock file, or every dependency pinned with `==`), runtime version pinned, a seed or fixture data, and a way to run on a spare port |
| 4 | As 3, plus CI running tests, lint and build on every push, and a clear failure when something is missing |

### 9. Safety — weight 5

| Level | Condition |
| --- | --- |
| 0 | Secrets in the repo, or no way to tell |
| 1 | No secrets in the tree, but none are kept out either |
| 2 | `.env` ignored, an example env file |
| 3 | As 2, plus dependency audit or update tooling, and authentication and permissions described |
| 4 | As 3, with secret scanning and a check in CI |

Look through the files and the last 50 commits' diffs for keys, tokens and
passwords. If you find a real secret, record it in the report by file and line,
never by value, and put "rotate it" first in the uplift plan.

## Caps

Apply in order; the lowest cap wins. Say which applied, and why.

- **No runnable tests** (area 1 is 0 or 1): the total can't exceed **50**. A
  reviewer can't verify what nothing can run.
- **No written setup and test commands** (area 5 or 8 is 0): at most **60**.
- **Real secret found**: at most **40** until it is rotated.
- **Documentation that is wrong** (two of five spot-checked claims wrong):
  area 4 is capped at level 1, and the total at **70**.

## Bands

| Score | Band | Meaning |
| --- | --- | --- |
| 85–100 | **Ready** | The factory can build here. Expect reviews to be meaningful |
| 70–84 | **Nearly ready** | Start with low-risk stories while the uplift plan is worked |
| 45–69 | **Needs work** | The factory can build, but reviewers have little to check against. Do the uplift plan first |
| 0–44 | **Not ready** | A factory run would produce changes nobody can verify. Do the uplift plan by hand or with a single agent |

## Output

Write to `<repo>/factory/assessment/` (create it):

### `ASSESSMENT.md` — the report

In this order:

1. A title with the repo name and date, then a block anyone can read at a glance:

   ```
   FACTORY READINESS: 62 / 100 — Needs work
   ```

   then one line saying what that means, and one line naming the biggest gap.
2. A **score table**: one row per area with weight, level (0–4), points and one
   line of evidence. Total row. Show not-applicable areas as `n/a`.
3. **Caps applied**, if any, and what lifts each.
4. **What the repo has**: stack, size (files, lines of source, of tests), how to
   run it, and what the tests did when you ran them (pass, fail, time).
5. **Gaps**, worst first, each with why it matters to a factory in a sentence.
6. **Assumptions** and what you couldn't check.
7. **Compared with last time**, if `factory/assessment/score-history.jsonl`
   exists: each area's change since the last assessment.

Be plain. Don't flatter: a repo that scores well still has things to fix, so list
at least three gaps unless you really can't find three.

### `UPLIFT.md` — for a coding agent

A document Claude Code or Antigravity can follow, in a fresh session, with only
this file and the repo. Start with a short brief: what the repo is, how to run
and test it, the score, and these rules for the agent:

- Work one task at a time, in order, on a branch off `base_branch`. Commit after each.
- Add tests, docs and test tooling only (for example a browser test tool as a
  dev dependency). Change application code only where a task says so, and
  only to make it testable, with a characterization test written first.
- Run the test command before and after every task. If a task makes a test fail,
  stop and say so.
- Mark each task `[x]` as it is done. Don't invent behaviour: where the code and
  the docs disagree, write what the code does and flag the difference.
- Never delete or weaken a test to get a green run.

Then the tasks, as checkbox lines in the factory's backlog form, ordered so that
verification comes first: (1) make the tests run, (2) characterization tests for
the riskiest entry points, (3) unit tests for the business logic, (4) UI tests, (5)
standards file, (6) architecture document and diagrams, (7) stories reconstructed
from the code, (8) infrastructure notes and CI. Put any secret rotation before
all of them.

Each task has: a one-line title, **where** (files or folders), **what** to produce,
**done when** (a check that can be run or read), and the area and the points
it should earn. Keep tasks small enough for one session. Tasks that need a person's knowledge, such as what a rule should be, are
marked `(needs owner)` and written as a question.

End with a **target**: the score if every task is done.

### `score.json` and `score-history.jsonl`

`score.json` holds the latest result. Area keys are `unit_tests`, `ui_tests`,
`characterization_tests`, `architecture_docs`, `coding_standards`,
`user_stories`, `infrastructure_diagrams`, `reproducible_build`, `safety`:

```json
{"date": "2026-12-02", "commit": "abc1234", "score": 62, "band": "Needs work",
 "caps": [], "areas": {"unit_tests": {"weight": 20, "level": 2, "points": 10.0}}}
```

Add one line with the same content to `score-history.jsonl` (append, never edit).
Include all nine areas, not only the one shown; use `"level": null` for not applicable.

### The terminal

Finish by printing the score block, the table in short form, the three biggest
gaps, and the paths of the three files. Do not paste either document.

## Rules for you

- Evidence or no points. Say what you saw, ran or counted.
- Don't run anything that changes the repo, sends data or needs credentials.
- Don't repeat the same score for a different repo from memory: measure each time.
- If the target isn't a repo, or has no source, say so and stop.
