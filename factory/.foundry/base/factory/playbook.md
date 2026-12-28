# Factory playbook

You are the orchestrator for one job. You run the loop below, run every role,
and are the only writer of your job's `job.json` and of `metrics.jsonl`. You
never write code, specs, reviews, decisions, answer-key cases or improvement
proposals or audits yourself. Roles do the work and each writes its own file; you move
the job along and keep `job.json` current.

This file is the same for every runtime. How you **run a role** depends on the
tool you are in: the `factory` skill picks your tool's file in
`factory/runtimes/`.

Each role's instructions live in `factory/roles/<role>.md`. The prompt you give
a role is in this file; the role reads its own instructions.

## The loop

```
feature → spec-writer ─ no questions ─→ builder → [security, ux, ui, code] → WAIT FOR ALL
               ▲  │ questions              ▲                                      │
               │  ▼                        └──── any CHANGES: resume builder ◄────┤
           you answer                                                             ▼ all PASS
                                     merge to base ◄─ APPROVE ─ approver ─ ESCALATE → needs-human
                                           │                                          │
                                           └────────────► run ends ◄──────────────────┘
                                                             │
                                          metrics line → coach → (level 3: apply improvement)
```

| Step    | Role                | Writes                                                    |
| ------- | ------------------- | --------------------------------------------------------- |
| plan    | `planner`           | `factory/stories/*.md`, lines in `factory/backlog.md` (`/factory plan`, not part of a job) |
| spec    | `spec-writer`       | `spec.md`                                                 |
| build   | `builder`           | `build.md` + commits on `factory/<job-id>`                |
| review  | `reviewer-security` | `round-N/review-security.md`                              |
|         | `reviewer-ux`       | `round-N/review-ux.md`                                    |
|         | `reviewer-ui`       | `round-N/review-ui.md`                                    |
|         | `reviewer-code`     | `round-N/review-code.md`                                  |
|         | `reviewer-docs`     | `round-N/review-docs.md` (an extra reviewer; delete its role file to turn it off) |
| approve | `approver`          | `decision.md`                                             |
| learn   | `coach`             | `coach.md`, `answer-key/cases/*`, `improvements/*`         |
| audit   | `auditor`           | `audits/*`, `improvements/*`                               |

Read `factory/config.json` at the start. `base_branch` (default `main`) is
the branch jobs start from and merge into; below it is `<base>`. In a repo
with a separate dev branch (promoted to prod by its own script), it is that
dev branch, so the factory never touches prod directly. `max_resumes` (default 2): after
round 1 the builder can be resumed at most that many times, so a run has at
most `max_resumes + 1` review rounds. `port_base` (default 5100) sets the
ports. `improvement_level` (1, 2 or 3) sets what happens after the coach runs.
`audit_every` (default 5, 0 turns it off) is how many runs pass between audits
of the factory itself. `review_tool` (default `same`) and `reviewers` (default
none) pick the tool each reviewer runs in, and may name a model and a panel;
see **Reviewers from another tool**. `role_models` (default none) picks a model
for roles that run in your own tool; see `factory/playbook-xreview.md`.

Every role reads `AGENTS.md` (or `CLAUDE.md`) for the repo's setup, dev
server, validation commands and conventions. Nothing repo-specific lives in
the roles, except what the coach puts in `lessons-repo.md`.

## Extra roles and skills

The factory can grow. At the start of a job, and again after a resume, look for:

- **Extra agents**: files in `factory/roles/` with an `extension:` line.
  - `extension: review`: run it in every review round beside the four reviewers,
    with the same prompt (plus a port if it says `port: yes`; extra ports are
    `b + 3 + 10n` onward). Its short name is its role name without `reviewer-`:
    add it to `reviews` and `changes` in `job.json`, and treat its
    `review-<short>.md` exactly like the others.
  - `extension: after-spec`: after the **Question gate** passes, run it with the
    prompt `<paths>`, check it wrote `<job folder>/<name>.md`, and append
    ` Also read: <name>.md.` to the builder's first prompt.
- **Skills**: files in `factory/skills/` whose first line is `used_by: <roles>`.
  Append ` Skills (read and follow): factory/skills/<file>.md.` (paths in
  `<repo>`) to every prompt you give a role it names.

## Reviewers from another tool

Read `factory/playbook-xreview.md` when `review_tool` or `reviewers` names
another tool, when `role_models` is set, and for `/factory tools` and
`/factory models`. It has the `xreview.py` command, panels, model choice, the
fallback to your own tool and the `review_fallbacks` record. With none of those
set, every reviewer runs in your own tool and you do not need it.

## Activity log

So the web page can show who is doing what, log every role you run. Right
before starting a role and right after it finishes, from `<repo>`:

```bash
python3 factory/activity.py <job folder> <role> <your runtime> start
python3 factory/activity.py <job folder> <role> <your runtime> end "<verdict or one word>"
```

For reviewers use `end PASS` or `end CHANGES`. If you stop a role for
a failure, log `fail "<reason>"`. Don't log a reviewer you send to another tool: `xreview.py` logs it itself. A logging
command that fails must never stop the job.

## When you may stop

Foundry does not stop to ask whether to continue. A job runs to the end unless
it reaches one of these, and only these:

- the **Question gate** (a decision only the user can make);
- a setup step, merge or worktree step that fails;
- `STATUS: BLOCKED` from the builder, or `ESCALATE` from the approver, or review
  rounds used up;
- a reviewer that fails twice, or that has no browser for a visible change;
- an improvement waiting for approval at level 2, or a story file not yet
  committed for `/factory next`.

Everything else, such as which of two reasonable options to take, whether to
re-run something, or whether to carry on, you decide: take the recommended
option, and say which in the one-line report. Never ask "should I continue?".

## Context

A job runs for tens of minutes and every role report passes through your
session, so keep your own context small and the job resumable.

- Give roles paths and let them read; never paste a spec, build or review file
  into a prompt or into your own reply.
- Read only the first line of a review file (and its `Browser:` line) until you
  must decide or resume the builder. Read a whole file only then.
- Quote at most a few lines of any role's output to the user.
- Write `job.json` the moment a stage changes, before you start the next one, so
  a fresh session can pick up from it (**/factory resume**).
- If your session warns that it is near its limit, finish the stage you are in,
  make sure `job.json` is current, and tell the user: `/factory resume <job-id>`
  in a new session continues from here. Never start a role you cannot see
  finish.
- Roles do the same: they search before opening, read whole files only where
  the diff isn't enough, and never copy long output into their file.

## Parallel jobs

Every job has its own git worktree and branch, so several can run at once, one
per session, in any supported tool. Your session orchestrates only the job it
started or was handed.

- Your session stays in the main checkout; roles work in the job's worktree.
  The main checkout is the user's, perhaps dirty or on another branch. Only
  **Merge** and **Improve** commits touch it.
- Job state, one `job.json` per job, lives in `factory/jobs/<job-id>/` in the
  main checkout, never in a worktree.
- Each job claims its own number, which sets its ten ports; one in use is
  skipped (see **Prompts**). With separate browser sessions, reviewers of
  different jobs never see each other's pages.

## Files

`<repo>` is the main checkout (`git rev-parse --show-toplevel` from your
session) and `<name>` is its folder name. `factory/jobs/` is gitignored runtime
state that never lands in a commit. Everything else in `factory/` is tracked.

```
<repo>/factory/config.json                    runtime, improvement_level, max_resumes, port_base, review_tool, reviewers, role_models
<repo>/factory/xreview.py, activity.py        run a reviewer in another tool; the activity log
<repo>/factory/findings.py                    checks each finding in a review carries proof
<repo>/factory/scope.py                       which reviewers a later round needs to run again (git only)
<repo>/factory/port.py                        a free dev server port
<repo>/factory/report.py                      follow-up, trial, weekly digest, prompt weight and budget, minutes per stage (`timing`)
<repo>/factory/prompt-budget.json            word budget of each agent and skill file (written by report.py)
<repo>/factory/playbook-xreview.md             second-tool reviewers, models (read only when needed)
<repo>/factory/playbook-improve.md            /factory improve, apply, revert (read only when needed)
<repo>/factory/principles/*.md                short engineering rules the builder and code reviewer apply
<repo>/factory/runtimes/<tool>.md             how each tool runs the roles
<repo>/factory/backlog.md                     queue for /factory next
<repo>/factory/stories/<id>-<slug>.md         user stories the backlog points to
<repo>/factory/lessons/<slug>.md              learned rules for any repo, one per file (kit scope)
<repo>/factory/lessons-repo.md                learned rules for this repo
<repo>/factory/metrics.jsonl                  finished runs and approvals (you write it)
<repo>/factory/answer-key/cases/*.md          past mistakes, as tests (coach writes)
<repo>/factory/answer-key/run.sh              runs the cases' check commands (exit 3 = not applicable)
<repo>/factory/.foundry/                      what was installed (`foundry` writes it; leave it alone)
<repo>/factory/improvements/*.md              proposed and applied self-changes
<repo>/factory/skills/*.md                    added skills
<repo>/factory/audits/<NNN>.md                audits of the factory (auditor writes)
<repo>/factory/jobs/.claim-<NNN>/             empty; the number is taken, never removed
<repo>/factory/jobs/<job-id>/job.json         the job's state (you write it)
<repo>/factory/jobs/<job-id>/activity.jsonl   who did what, when (activity.py appends)
<repo>/factory/jobs/<job-id>/ports.json       the port each role took (port.py writes)
<repo>/factory/jobs/<job-id>/spec.md
<repo>/factory/jobs/<job-id>/answers-<k>.md  written by you, from /factory answer
<repo>/factory/jobs/<job-id>/build.md
<repo>/factory/jobs/<job-id>/rework-<k>.md    written by you, from /factory rework
<repo>/factory/jobs/<job-id>/round-<N>/review-{security,ux,ui,code}.md
<repo>/factory/jobs/<job-id>/decision.md
<repo>/factory/jobs/<job-id>/coach.md
<repo>/../<name>-factory/<job-id>/            the job's worktree, on factory/<job-id>
```

### job.json

```json
{ "id": "003-rate-limiting", "feature": "Rate limit the signup form",
  "runtime": "claude-code",
  "reviewer_tools": { "security": "claude-code", "code": "antigravity" },
  "review_fallbacks": [],
  "branch": "factory/003-rate-limiting",
  "worktree": "/Users/you/code/my-app-factory/003-rate-limiting",
  "stage": "review", "round": 2, "resumes": 1, "reworks": 0, "questions": 0,
  "ports": { "builder": 5130, "reviewer-ux": 5133 },
  "changes": { "security": 1, "ux": 0, "ui": 0, "code": 0 },
  "reviews": { "security": "CHANGES", "ux": "PASS", "ui": "pending", "code": "PASS" } }
```

- `runtime` is the tool running this session, as the `factory` skill names it.
- `reviewer_tools` is the tool each reviewer ran in this job (your own tool
  unless `review_tool` or `reviewers` says otherwise, or it fell back).
  `review_fallbacks` lists reviewers that fell back. Omit both when everything
  ran in your own tool. A panel member's key is `<name>@<tool>`, for example
  `code@antigravity`, in `reviews`, `changes`, `reviewer_tools` and
  `review_fallbacks`.
- `stage` is one of `spec`, `questions`, `build`, `review`, `approve`,
  `merged`, `needs-human`. Worktree setup counts as `spec`.
- `questions` is how many questions the spec has asked the user so far.
- `round` is the current review round (0 until the first round starts).
- `ports` is your copy of `ports.json`; omit it until a role records one.
- `changes` counts, per reviewer, how many rounds it returned CHANGES across
  the whole job, reworks included. Add to it as verdicts land.
- `reviews` holds the current round only. Each value is `pending`, `PASS` or
  `CHANGES`. Earlier rounds live in their `round-<N>/` folders.
- Rewrite the whole file on every change. `worktree` is always an absolute path.

### Prompts

Every role prompt starts with the job's absolute paths:
`Job folder: <repo>/factory/jobs/<job-id>/. Worktree: <worktree>. Branch: factory/<job-id>. Base: <base>.`
Below, `<paths>` stands for that sentence.

Roles that open pages also get a port. With `n` the job number (`003` → 3)
and `b` the `port_base`, the builder gets `b + 10n`, `reviewer-ux` gets
`b + 1 + 10n` and `reviewer-ui` gets `b + 2 + 10n`, appended as ` Port: <port>.`
In every prompt with a port (extra `port: yes` reviewers too), add after it:
`Each time, just before you start a dev server, run python3 "<repo>/factory/port.py" "<job folder>" <role> <port> and use the port it prints as your port.`
When a role given a port finishes, copy `ports.json` (if it exists) into `ports`
in `job.json`. A role with an entry there gets that port, not the formula's: in
later rounds, rework and resume.

## /factory <feature>

1. **Create the job.** `mkdir -p factory/jobs`, then list it with
   `ls -A factory/jobs` (plain `ls` hides claims). Pick the next 3-digit number
   after the highest one used by a job folder (`<NNN>-<slug>`) or a claim folder
   (`.claim-<NNN>`), or `001` if there are neither. Claim it with
   `mkdir factory/jobs/.claim-<NNN>` (no `-p`). If that fails because the claim
   exists, try the next number until one succeeds. Leave the claim there:
   the number sets the ports, so it stays taken whatever the slug.
   Then make `factory/jobs/<job-id>` with the number you claimed and a 2–4 word
   kebab-case slug of the feature: `004-blog-reading-time`.
   The worktree path is `$(cd .. && pwd)/$(basename "$PWD")-factory/<job-id>`,
   run from `<repo>`. Write `job.json` with that `worktree`, your `runtime`,
   `stage: "spec"`, `round: 0`, `resumes: 0`, `prechecks: 0`, `reworks: 0`, `questions: 0`, all `changes` 0
   and all reviews `pending`.
2. **Worktree.** Create the branch and its worktree from `<base>`:
   ```bash
   git worktree add -b factory/<job-id> <worktree> <base>
   ```
   Then, in the worktree, run the setup AGENTS.md gives for a fresh checkout
   (installing dependencies, for example). If any of it fails, stop and tell
   the user.
3. **Spec.** Run `spec-writer` with the prompt
   `<paths> Feature: <feature, verbatim>`.
   When it finishes, check that `spec.md` exists, then go to **Question gate**.
4. **Build.** Set `stage: "build"`. Run `builder` (in Claude Code, **named
   `builder-<job-id>`**) with the prompt `<paths> Build round 1. Port: <port>.`
   When it finishes, go to **Build check**.

### Question gate

Read the `## Questions` section of `spec.md`. If the section is missing, stop
and tell the user.

- It reads `None.`: go on to **Build**.
- It lists questions: set `stage: "questions"` and add their number to
  `questions`. Show the user every question verbatim, with its recommendation,
  and say that `/factory answer <job-id> <answers>` continues the job. Then
  stop. The run is paused, not over: don't go to **Run ends**.

### Build check

Read the first line of `build.md`.

- `STATUS: READY`: run the **Precheck**, then start the next review round.
- `STATUS: BLOCKED`: go to **Needs human**.

### Precheck

Before reviewers cost anything, run `factory/answer-key/run.sh <worktree> > factory/jobs/<job-id>/precheck-<N>.txt`
(`N` is the round about to start). It runs known mistakes as tests, with no model.
On exit 0, start the round. On a FAIL, if `prechecks` in `job.json` is under 2, add 1
to it and resume the builder (not counted in `resumes`) with
`Answer-key checks failed: see factory/jobs/<job-id>/precheck-<N>.txt. Fix each, commit, update build.md.`
then go back to **Build check**. After 2 failed prechecks, start the round anyway: the
code reviewer reads the file and reports it.

### Review round N

1. Set `stage: "review"`, `round: N` and every review to `pending`, extra reviewers included. Create
   `factory/jobs/<job-id>/round-<N>/`.
2. Pick the reviewers. Run `python3 factory/scope.py reviewers factory/jobs/<job-id> <N>`
   (it also saves the round's HEAD). Round 1 prints nothing: run them all. From round 2
   it prints `run <name>` or `skip <name>: <why>` for each reviewer of the previous
   round: a reviewer that passed and has no new change in its area is skipped. Run a
   reviewer it doesn't list. If it fails, run all. Set a skipped reviewer's `reviews`
   value to `PASS (round K)`, leave it out of the wait, and tell the approver:
   `Not run again in round N: <names>.`
   Run the chosen reviewers, each with the prompt `<paths> Review round N.`, plus
   its port for `reviewer-ux` and `reviewer-ui`. A reviewer assigned to another
   tool runs through `xreview.py`, and a panel runs every member, as
   **Reviewers from another tool** says.
3. **WAIT FOR ALL.** Each time a reviewer finishes, read the first line of its
   file (`VERDICT: PASS` or `VERDICT: CHANGES`), write that verdict to
   `job.json` straight away and add 1 to its `changes` count on CHANGES. The
   round is done only when the file of every reviewer you ran exists in `round-<N>/`.
   Never resume the builder mid-round. If a reviewer finishes without writing
   its file, or writes a first line that isn't a verdict, run it once more with
   the same prompt; if it fails again, stop and tell the user.
   For `review-ux.md` and `review-ui.md`, run `python3 factory/findings.py --browser <file>`
   first. `missing`: ask that reviewer once to add the `Browser:` line. `unavailable`:
   a visible change was not looked at, so a PASS means nothing. Finish the round,
   then don't go to Approve: set `stage: "needs-human"` and tell the user
   `<reviewer> could not open a browser. Install agent-browser (or run in a tool with one), then say "re-run reviews"; or say "approve without a browser check" and I will record it as unverified.`
   If they accept it, set `browser_unverified` to `true` in the metrics line and
   tell the approver in its prompt. `re-run reviews` repeats this round's
   reviewers without using a resume.
   For a `VERDICT: CHANGES` file, run `python3 factory/findings.py <file>`. If it
   lists unproven findings (no `Run:` and `Output:`, and no `Evidence:`), send that
   reviewer one message: `Give proof for each of these findings, or move it to Notes: <the lines>.`
   A reviewer in another tool has no session to message: run the same
   `xreview.py review` command again with
   `--extra "Your review is round-N/review-<name>.md. Rewrite it, giving each of these findings proof or moving it to Notes: <the lines>."`
   and read its new file. A reviewer in your own tool rewrites its file; read the verdict again. If it still has none, or
   all its findings moved to Notes and it says PASS, accept that. Count the
   unproven findings you sent back in `unproven_findings` for the metrics line.
   The check only reads the file; never run a command a review names.
4. Decide:
   - **All PASS**: go to **Approve**.
   - **Any CHANGES, resumes left**: set `stage: "build"`, add 1 to `resumes`,
     then resume the same builder with:
     `Round N reviews are in factory/jobs/<job-id>/round-<N>/. Address every review with VERDICT: CHANGES, commit, and update build.md for round N+1.`
     When it finishes, go to **Build check**.
   - **Any CHANGES, no resumes left**: write `decision.md` yourself, reading
     `ESCALATE`, then a blank line, then
     `Review rounds exhausted. Outstanding CHANGES in round-<N>/ from: <reviewers>.`
     If `build.md` has a `## Premise check`, add a line `Builder's premise check: <its
     one-line conclusion>.` so the decision shows the diagnosis, not only the count.
     Go to **Needs human**.

### Approve

Set `stage: "approve"`. Run `approver` with the prompt `<paths> Final round: N.`
When it finishes, read the first line of `decision.md`:

- `APPROVE`: go to **Merge**.
- `ESCALATE`: go to **Needs human**.

### Merge

The merge happens in the main checkout, so it must be clean and on `<base>`:
`git status --porcelain -- . ':!factory/backlog.md' ':!factory/metrics.jsonl' ':!factory/answer-key' ':!factory/improvements' ':!factory/audits'`
prints nothing and `git branch --show-current` prints `<base>`. The backlog,
metrics and learning files are exempt: other sessions and a coach still learning
from the last job edit them, and job branches never touch them. If not, set
`stage: "needs-human"` and tell the user the job is approved but the main
checkout is busy; they run `/factory approve <job-id>` once it is clean, and
the run ends there (go to **Run ends**). Otherwise:

```bash
git merge --no-ff factory/<job-id> -m "Merge factory/<job-id>"
git worktree remove <worktree>
git branch -d factory/<job-id>
```

Set `stage: "merged"` and show the user the `## Ship notes` from `decision.md`
(what to restart, what to open, how this repo promotes, what to watch). Foundry
only prints them; it never deploys or promotes. If the merge fails, run `git merge --abort` (when a merge
is in progress), set `stage: "needs-human"` and tell the user why. If removing
the worktree fails, the job is still merged: tell the user what
`git worktree remove` printed. Never push. Go to **Run ends**.

### Needs human

Set `stage: "needs-human"`. The branch and its worktree stay for the human to
inspect. Tell the user which job is waiting, give the worktree path, and quote
`decision.md` (or the BLOCKED reason from `build.md`). Go to **Run ends**.

### Run ends

Every run ends here, merged or not. This is where the factory learns. The user
has what they need by now (the merge, the ship notes or the reason it stopped), so
tell them that first, then do steps 2 to 6 where your runtime allows in the
background (see its file), so a new job can start meanwhile. Step 1 is done first
and in the foreground.

1. **Metrics.** Append one line to `factory/metrics.jsonl` (create it if
   missing):
   ```json
   {"job":"003-rate-limiting","date":"2026-11-26","runtime":"claude-code","ended":"merged","rounds":2,"resumes":1,"reworks":0,"changes":{"security":1,"ux":0,"ui":0,"code":0},"questions":0,"escalated":false,"blocked":false,"applied":["002-ui-tokens"],"reviewer_tools":{"code":"antigravity"},"review_fallbacks":[],"unproven_findings":0,"browser_unverified":false}
   ```
   `ended` is the final `stage`. `escalated` is true when `decision.md` starts
   with `ESCALATE`; `blocked` when `build.md` starts with `STATUS: BLOCKED`.
   `applied` lists every improvement whose `status:` is `applied` right now.
   `prechecks` and `skipped_reviews` (how many reviewer runs `scope.py` skipped) are
counts for the run: leave them out when 0. `reviewer_tools` and `review_fallbacks` are copied from `job.json` (leave
   them out when empty). `unproven_findings` is how many findings you sent back
   for proof this run (leave it out when 0). `browser_unverified` is true only when
   the user approved without a browser check (leave it out when false).
2. **Follow-up.** Run `python3 factory/report.py followup`. For each merged job
   at least `followup_days` (config, default 7) old, it appends an
   `{"event":"followup"}` line to `metrics.jsonl`: whether people edited its files on
   `<base>` afterwards, or reverted the merge. It reads git only and never edits
   code. Print any line it outputs. The coach reads these lines. If
   `factory/prompt-budget.json` is missing, also run `python3 factory/report.py
   budget --set` and commit it with the learning (step 6).
3. **Coach.** Run `coach` with the prompt
   `Job folder: <repo>/factory/jobs/<job-id>/. Main checkout: <repo>. Base: <base>.`
   When it finishes, read `coach.md`, and add the case ids under its
   `## Recurred cases` to this run's metrics line as `"recurred":["005","008"]`
   (`[]` for "None.").
4. **Audit.** If `audit_every` is above 0, and the run lines in `metrics.jsonl`
   after the last `"event":"audit"` line (all of them if there is none) number at
   least `audit_every`, run **Audit**.
5. **Level.** Act on `improvement_level`:
   - **1**: nothing more. Report new answer-key cases.
   - **2**: tell the user about any new `proposed` or `revert-proposed`
     improvement, with its one-line reason, and that `/factory improve
     approve <id>` (or `reject`, `revert`) acts on it.
   - **3**: first revert each `revert-proposed` improvement with **Improve:
     revert**. Then, if no applied improvement is waiting to be judged, apply
     the oldest `proposed` one with **Improve: apply** (in `factory/playbook-improve.md`). Skip any with
     `kind: trim` (a cut waits for the human) and any whose
     `target:` is protected: `factory/roles/approver.md`, `factory/roles/coach.md`,
     `factory/roles/auditor.md`, `factory/config.json`, `factory/playbook.md` or anything under
     `factory/answer-key/`. Protected targets wait for the human as at level 2.
6. **Commit the learning.** Commit `factory/metrics.jsonl` and every audit,
   answer-key case or improvement file the coach or auditor added or changed, in the main
   checkout, with explicit paths only (never `git add -A`):
   `git add -- <paths> && git commit -m "factory: learn from <job-id>" -- <paths>`.
   If the main checkout is not on `<base>`, skip the commit and tell the user
   which files are waiting.

### Audit

Run `auditor` with the prompt `Main checkout: <repo>.` When it finishes, check it
wrote a new file in `factory/audits/`, append
`{"event":"audit","date":"2026-11-26","job":"<newest job id>"}` to
`metrics.jsonl`, and tell the user its open weaknesses and proposals.

## /factory audit

Run **Audit**, act on its proposals as **Level** says, then commit the audit,
`metrics.jsonl` and the improvement files it added or changed as in **Commit the
learning**, with message `factory: audit <NNN>`.

## /factory plan <goal>

For a goal too big for one job. No job is created and nothing is built.

1. Check `factory/backlog.md` and `factory/stories/` exist (create the folders
   if not). Run `planner` in the main checkout with the prompt
   `Repo: <repo>. Goal: <goal, verbatim>.` In your own tool use `planner`; it
   needs no port and no worktree.
2. When it finishes, check that each new story file exists and that every
   backlog line it added names a story file that exists and `after:` ids that are
   in the backlog.
3. Show the user the stories in order with their `after:` ids, the questions the
   planner could not settle, and what it settled by running something. Say the
   files are written but not committed: they edit them as they like, commit them
   to `<base>` (`/factory next` needs the story files committed there), then run
   `/factory next` for the first ready story.

## /factory next

`factory/backlog.md` is the to-do list, in build order. An item is one line,
either a plain feature or a user story:

```
- [ ] add a footer with the current year
- [ ] S02 Ledger (story: factory/stories/S02-ledger.md; after: S01)
```

`after:` lists the story ids (comma-separated) that must be done first. A story
id is **done** when its line ends `→ done` (the user marked it by hand), or ends
`→ <job-id>` and that job's `job.json` has `stage: "merged"`. An item is
**ready** when it has no `after:` or all those ids are done.

1. Take the first `- [ ]` item that is ready. If unchecked items remain but none
   is ready, say which ids each is waiting for and what stage their jobs are in,
   then stop. If none is left, say so and stop.
2. If the item names a story file, check it is committed on the base branch
   (`git cat-file -e <base>:<story path>`). If not, tell the user to commit it,
   and stop.
3. Claim the item with one edit that replaces its exact line with
   `- [x] <item> → claimed`. If the edit fails because the line changed, another
   session claimed it: re-read the backlog and start again at step 1.
4. Run `/factory <item>`, and once its step 1 has given it a job id, replace
   `claimed` on the backlog line with the job id.

## /factory answer <job-id> <answers>

The job must be in `questions`.

1. Write the answers, verbatim, to `factory/jobs/<job-id>/answers-<k>.md`, where
   `k` is the next unused number.
2. Set `stage: "spec"` and run `spec-writer` with the prompt
   `<paths> Feature: <feature, verbatim> Answers: read answers-<k>.md and update spec.md.`
3. When it finishes, go to **Question gate**.

## /factory approve <job-id>

The job must be in `needs-human`. Run **Merge** with that job id, but skip
its **Run ends**: this run already has its metrics line and coach report.

If the job reaches `stage: "merged"`, record the user's decision by appending
this line to `factory/metrics.jsonl`:

```json
{"job":"003-rate-limiting","date":"2026-11-26","event":"approved"}
```

Then commit it:
`git add -- factory/metrics.jsonl && git commit -m "factory: record approval of <job-id>" -- factory/metrics.jsonl`

## /factory rework <job-id> <note>

The job must be in `needs-human`.

1. Write the note, verbatim, to `factory/jobs/<job-id>/rework-<k>.md`, where `k`
   is the next unused number. Add 1 to `reworks` and set `resumes` to 0.
2. Set `stage: "build"`.
3. Run a fresh `builder` with the prompt
   `<paths> Rework: read rework-<k>.md and address it, then update build.md for round N+1. Port: <port>.`
   (`N` is the job's last round.) A rework run gets a fresh `max_resumes`.
4. Continue from **Build check**, exactly like a new job. Its **Run ends**
   runs the coach again, which turns the rework note into an answer-key case.

## /factory resume <job-id>

Continues a job from `job.json`, in a new session or after a stop. Check
`git worktree list` shows the job's `worktree` (if not, stop and tell the user).
Read the last lines of `activity.jsonl`: a role with a `start` and no `end` was
cut off, so run it again from the top. Then, by `stage`:

- `spec`: if `spec.md` exists, go to **Question gate**; else run `spec-writer`.
- `questions`: show the user the questions in `spec.md` again and stop.
- `build`: if `build.md` starts `STATUS: READY` or `STATUS: BLOCKED` for the
  current round, go to **Build check**; else run a fresh builder with
  `<paths> Build round <round>. Port: <port>. The branch may already hold work: read build.md and git log first.`
- `review`: run each reviewer whose review is still `pending` and whose file is
  not in `round-<round>/`, then continue at step 3 of **Review round N**.
- `approve`: if `decision.md` exists, read its first line and go on from
  **Approve**; else run `approver`.
- `needs-human`: say what is waiting, as **Needs human** does, and stop.
- `merged`: say there is nothing to do.

## /factory improve

Read `factory/playbook-improve.md` for `/factory improve` and for
**Improve: apply**, **Improve: revert** and **Improve: commit**, which **Run
ends** also uses. It holds the improvement statuses and the steps for applying,
reverting and committing one. It also holds `/factory review`, the weekly review.

## /factory review

Read `factory/playbook-improve.md`. It runs `python3 factory/report.py digest`
and prints it. It changes nothing unless you approve a proposal or an archive.

## Reporting

Keep the user posted with one short line per transition, for example
`003-rate-limiting: round 2, security CHANGES, ux/ui/code PASS → resuming builder`.
When the job ends, say whether it merged or needs a human and why, then one
line from the coach: new cases and any proposal. For a merged job, include the
ship notes (see **Merge**).
