# How the factory has improved

What changed in the factory because of real runs, and what is still open. The
procedure itself is in [`kit/factory/playbook.md`](../kit/factory/playbook.md).

Figures are from the first test repo (a Flask app built from 19 user stories and
features, jobs 001–019, 27–30 November 2026): 24 finished runs, 45 answer-key
cases (5 with automatic checks), one audit.

## Version 1: the first 16 jobs

The loop was spec → build → four reviews → approve → learn, with a coach that
could have one proposal open at a time.

| What the runs showed | Evidence |
| --- | --- |
| It stopped for the owner too often | 12 of 19 runs ended `needs-human`. Most escalations were about new dependencies, new tables or product questions, and most were merged as they were |
| Learning froze | Proposal 002 waited from job 005 to job 016, and the coach could propose nothing else meanwhile |
| Judging was noisy | Rule 001 was marked for revert on the average of all code findings, although the mistakes it targets had not come back |
| Decisions were lost | `/factory approve` recorded nothing |
| A criterion could be impossible | Job 016 needed a market-hours check and was built on a weekend, so it ended `BLOCKED` |
| Mistakes did become tests | Each defect was turned into an answer-key case that later reviews checked |

## Version 2: changes to the factory

| Change | Answers |
| --- | --- |
| **Question gate.** The spec lists what only you can decide, and the job pauses for `/factory answer` before the build. What you approve there, the approver doesn't stop for again | Late stops |
| **Queued proposals.** Any number can wait; one applied change is on trial at a time | Frozen learning |
| **Judging by recurrence.** Reviewers tag findings `[case NNN]` or `[new]`; a rule is kept if its target cases don't come back over 3 runs | Noisy judging |
| **Recorded approvals.** An `approved` line in `metrics.jsonl` | Lost decisions |
| **Time-dependent criteria.** The spec says what passes when the condition isn't available | Job 016's block |
| **Auditor.** Grades the factory itself, never reports it as finished, and can propose new agents and skills | Nothing judged the factory as a whole |
| **Base branch and user stories.** Configurable base branch; backlog items can point to story files with `after:` dependencies | Repos with a dev branch; larger plans |

## Version 3: a second tool, proof, and a test of the review

Added after the first runs. What each answers:

| Change | Answers |
| --- | --- |
| **Reviews in a second tool, with a chosen model, and review panels** | Reviewers sharing the builder's blind spots |
| **Proven findings only.** A finding needs a command and its output, or a path and line | Findings that were guesses |
| **Enforcement ladder.** Each case records `enforced_by`; a mistake that returns after being only a note is reported as never enforced | Cases that were only words |
| **Browser rule.** `ux` and `ui` must open the page; with no browser the job stops | Reviews that judged a page from its diff |
| **Not-applicable checks** (exit 3) | A check that passed because the code it guards wasn't there |

Then, from comparing the factory with other published workflows (3.4):

| Change | Answers |
| --- | --- |
| **Docs reviewer** (an extra reviewer) | Documentation that nobody owned; docs findings had caused an escalation |
| **Ship notes** from the approver | A hand-off the orchestrator had to improvise after a merge |
| **Premise check** in the builder | A finding that survives a fix being fixed by a third guess |
| **Context guard, `/factory resume`, a shorter playbook** | Long jobs with no rule for context, and no way to continue after a stop |
| **Only listed stops** | A job pausing to ask whether to go on |
| **`/factory plan`** | Big goals the user had to split into stories by hand |

Then, from comparing the factory with a published self-improving bot team (3.5):

| Change | Answers |
| --- | --- |
| **Follow-up after merge** (`report.py followup`) | Scores came only from reviewers; nothing showed whether a merged job was later edited by hand or reverted |
| **Trial view** in `/factory improve` | An applied improvement was judged by the coach after 3 runs, but nobody could see the trial in progress or the before and after |
| **`/factory review`** (weekly digest, archive) | No single short look at what to change; answer-key cases only ever grew |

All three are worked out from git and `metrics.jsonl` by one script
(`factory/report.py`), so they cost no model time. They are tested on fixtures
only; no real job has run with them yet.

Then, because adding without cleaning can make the agents worse (3.6):

| Change | Answers |
| --- | --- |
| **Prompt budget** on every agent, skill and rule file; an addition past the limit is refused unless it replaces text with less | Prompt files only ever grew: 21,600 words across 49 files, with no rule that removes any |
| **`report.py prompts`** and a Prompt weight section in `/factory review` | No view of size, growth, stale references, lines naming one job, or repeated sentences |

The budget only stops growth. In 3.7 the audit proposes the cuts and the factory
requires proof that a trimmed agent still works:

| Change | Answers |
| --- | --- |
| **Read cost per role** (`report.py reads`) | The biggest weight was what roles are told to read, not their own length: on a real repo the coach read about 24,000 words a run and the builder 8,800, mostly answer-key cases |
| **Coach and auditor read cases by symptom line** | Reading every case in full just to find duplicates |
| **Prompt review in the audit** (`kind: trim`) | Nobody ever proposed removing text; it checks the repo's own records first, because a paragraph that looked like legacy was still needed by three real improvements |
| **Seeded-test gate** on a trim to a reviewer, and a **trial** that reverts a trim that made runs worse | A shorter reviewer that no longer catches the bugs |
| **Stale proposals marked** in `/factory review` | Five of eight proposals in one repo waiting with no decision |

Tested on fixtures and on a read-only copy of a real repo's factory folder; no
real audit has proposed a trim yet.

The seeded-bug test ([GOLDEN-TEST.md](GOLDEN-TEST.md)) checks that this works.
On a personal Flask app it found four of four seeded bugs, each with proof,
stayed quiet on a clean feature, and caught a case-sensitive filter that no unit
test covered. It also found three faults in the factory itself, fixed in 3.3.1
to 3.3.3: a review judged a page it never opened, a proof check that failed
a finding whose output was in a code block, and a check that passed when its
target was missing.

## Rules the factory proposed

Proposal numbers are the test repo's `factory/improvements/` records.

| # | Proposed by | Rule | Outcome | In this template |
| --- | --- | --- | --- | --- |
| 001 | coach, job 002 | Specs require the same input check on every path that takes the input | Rejected in the test repo, but its line is still in that repo's `lessons.md` | **Yes** (`lessons/same-check-every-path.md`) |
| 002 | coach, job 005 | Builds fix every instance of a review finding | Applied after 016, **reverted** after 3 runs: target case 004 recurred in job 017 | No |
| 003 | coach, job 016 | Specs work out every case of a manual docs procedure | Waiting | No |
| 004 | auditor | The builder reads every answer-key case, not only `build` and `all` | Applied after 019, **on trial** (cases 005, 024, 026, 033) | **Yes** (`roles/builder.md`) |
| 005 | auditor | New season-database tables of one kind count as pre-approved | Waiting (that repo only) | No |
| 006 | coach | An Assumption never asks the user anything; it goes under Questions | Waiting | No |
| 007 | coach, job 017 | Specs check each expected result in the docs against the code, and the order of procedures | Waiting | No |
| 008 | coach, job 018 | Builds update the docs a fix changes and reread the edited section | Waiting | No |

## First v2 runs

Jobs 017–019 are too few to prove anything.

- 017 and 019 merged without a stop. 018 escalated when review rounds ran out on
  a documentation finding, and was approved.
- The question gate asked 2 questions in job 017 and 1 in job 018. The
  recommendations were accepted each time.
- Review rounds did not fall: 3, 3 and 2.
- Older cases still recur: six in job 017, two each in 018 and 019.

## First audit: open weaknesses

The auditor ran during job 016, before any job had used the question gate, and
listed six.

| Weakness | Status |
| --- | --- |
| The builder never saw most answer-key cases | Proposal 004, on trial |
| The owner is stopped for decisions they always accept | Question gate added; proposal 005 waiting |
| Real defects are parked in reviewer Notes and nothing tracks them | No proposal yet |
| The security reviewer has never asked for a change: blind, or not needed here? | Unproven in that repo. In a later seeded-bug test it found a missing login check and unescaped output with proof |
| Learning is slow and its records are inconsistent (001 rejected but in effect) | Open |
| No role owns documentation procedures | Proposals 003, 007 and 008 cover parts of it |

## Version 3.8: less waiting

| Change | Why |
| --- | --- |
| Precheck | Answer-key checks run before any reviewer; a failure goes to the builder first (at most 2, not counted as resumes) |
| Scoped re-review | From round 2, a reviewer that passed and whose area has no new change is not run again (`scope.py`, git only) |
| Learning in the background | The result is reported first; coach, audit and commit finish afterwards in Claude Code |
| `report.py timing` | Minutes per stage from `activity.jsonl`, so the saving can be measured |

Real jobs in one repo had 2.4 review rounds on average and the first build took 25 to
35 minutes; the build is model time and is not changed. Not yet measured on a live job.

## Version 3.8.1: parallel sessions

| Change | Why |
| --- | --- |
| Claimed job numbers | A job number is claimed with `factory/jobs/.claim-<NNN>`, so two sessions with different job names can no longer both take 004 (and its ports) |
| Free-port check | Before starting a dev server, a role asks `port.py` for a port: one in use is skipped within the job's block, and the choice is kept in `ports.json` |

Before this, two sessions with different job names could both take 004, so their
dev server ports collided.

## Version 3.8.2: a corrupt ports.json

| Change | Why |
| --- | --- |
| Corrupt `ports.json` ignored | `port.py` stopped with a traceback, or gave out another role's port. It now says so in one line, treats the file as holding no ports, answers, and rewrites it if it can |

## Known limits

- A rule can pass its trial only because the mistake had no chance to happen.
- A rule can fail it unfairly. 002 is about fixing review findings, but its
  target recurred in a first-round review, before there was anything to fix.
- One change on trial at a time means a queue: the five waiting proposals need at
  least 15 more runs to all be judged.
- Only 5 of 45 cases check themselves. The rest depend on a role reading them.
- Answer-key cases stay in their repo, so a new install starts with none.
- No new agent or skill has been proposed yet, so that path is untested.

## Adding to this file

After `sync-back.sh` brings a change into the template, add its row here: the
proposal, the evidence, the outcome and whether the template carries it.
