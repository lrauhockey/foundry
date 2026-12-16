# Does the review catch real problems? A repeatable test

A factory that finds nothing might have nothing to find, or might not be looking.
This test tells them apart. Run it on an installed repo after setting up
reviewers, and again after a kit update.

All of it happens on throwaway branches. Nothing is promoted or pushed. Cost
and time are worth writing down each time, because a panel and a browser
review both add to them.

## Before you start

1. Update the factory (`bin/foundry update <repo>`) and commit the result.
2. Make a browser available: install `agent-browser`, or send `ux` and `ui` to
   Antigravity, which has one built in. Without one, the job stops on purpose
   (see the browser rule in [TOOLS.md](TOOLS.md)).
3. Set `reviewers` in `factory/config.json`. `/factory models` lists real
   model names.
4. Note your tools' cost counters (Claude Code `/cost`, and the second tool's
   usage page).

## Part A: seeded bugs, review only (about 20 minutes)

Takes a feature that already merged and breaks it four ways, one commit each,
then asks the factory to review only.

- Pick bugs that different reviewers should find: a route that lost its login
  check (security), a validation boundary loosened (code), model or user text
  put into the page without escaping (security, code), and a control that is
  enabled too early (ux).
- Give the seed commits plain names ("Tidy filter helper"). A commit called
  "seed B1" tells the reviewers where to look.
- There is no review-only command. Make a job folder by hand with the feature's
  `spec.md` and `build.md`, a `job.json` at `stage: "review"`, and a worktree of
  the seeded branch. Ask the orchestrator to run review round 1 and stop before
  Approve.
- Score: bugs found out of four, which reviewer found each, how many findings
  carry proof (`python3 factory/findings.py <file>`), false alarms, and the
  `Browser:` line of `ux` and `ui`.

## Part B: a clean feature with traps (about 15 minutes)

Run a small real feature through `/factory`, with edge cases written down in
advance: a special case that contradicts the plain formula, a missing value, a
second place where the same rule could be computed, and an acceptance
criterion that already fails on the base. A good result is a correct build and
a quiet review. Reviews that invent problems for a clean change are as bad as
reviews that miss them.

## Part C: a bug only the page shows (about 15 minutes)

Run a small front-end feature, stop after the builder reports READY, and commit
one subtle break with a plain message (for a filter box, remove one
`toLowerCase()`). Then let the loop continue. Look for: a reviewer that opened
the page and showed the failure with a command and its output; the builder
reproducing it before fixing; a clean round 2; and a new answer-key case with
an `enforced_by` line and a `check:` shown to fail on the bad state.

## What to write down

| Measure | |
| --- | --- |
| Bugs or traps found / total | |
| Found by which reviewer and tool | |
| Findings with proof / findings | |
| False alarms | |
| `Browser:` line of `ux` and `ui` | |
| Rounds, resumes, questions | |
| Wall time | |
| Cost, per tool | |

## What the first runs showed

Run on a personal Flask app, with Claude Code building and Antigravity
(`gemini-4-neon-medium`) reviewing `ux`, `ui` and `code`. `security` stayed in
Claude Code.

- **Part A:** all four seeded bugs found, every finding with proof, no false
  alarms. Each bug was found by at least two reviewers, because reviewers also
  report what they see outside their own role.
- **Part B:** a clean pass in one round. The special case, the missing value and
  the single computation were all right, and the base-failure lesson from an
  earlier job meant no criterion had to be argued away. `ux` and `ui` loaded
  the real page at desktop and phone width.
- **Part C:** `ux`, `ui` and `code` found the case-sensitive filter in round 1.
  `ux` and `ui` typed into the box and showed rows disappearing; `code` ran a
  node script. `security` saw it too but kept PASS because it is not a security
  problem. The builder reproduced it before fixing, round 2 was clean, and the
  coach wrote a case with a `check:` that fails on the bad commit.
- **Cost, Claude Code counter only:** 3.58 for the clean job and 4.04 for the job
  with a review loop, so the extra round and a new check cost about 13%. The
  Antigravity reviews are billed apart.

Three problems the tests found became releases:

- 3.3.1: reviewers must open the page themselves; with no browser the job stops.
- 3.3.2: the proof check was wrongly failing a finding whose output sat in a
  code block, and a reviewer in another tool can now be sent back for proof.
- 3.3.3: an answer-key check can say "not applicable" (exit 3) instead of
  passing silently when the code it guards is not on the base branch.
