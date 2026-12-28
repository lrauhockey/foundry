status: applied
target: factory/roles/spec-writer.md
scope: kit
targets: 001
source: coach
applied_after: 003-free-port-check

## Why
In 003-free-port-check the spec knew AGENTS.md asks for a docs line with a new kit
file, but put it off to backlog item P05 as an Assumption, and criterion 11 limited
the branch to five files. The docs review (round 1, finding 1) asked for the line,
the builder added it, and the approver had to escalate because criterion 11 was no
longer met: one extra round and one escalation for two lines of docs. The role
already says to ask before putting off a docs rule, but its rule on doc updates
doesn't say that a later job is no exception. A new lesson doesn't fit the lessons
word budget, and only the spec writer needs this.

## Expected effect
Over the next 3 runs, no spec puts off a required doc update without asking, or
limits changed files in a way that forbids one. Case 001 does not recur.

## Change
### Replace
```
- Include the doc updates the change needs (AGENTS.md and any docs it lists) as
  requirements.
```
### With
```
- Include the doc updates the change needs (AGENTS.md and any docs it lists) as
  requirements, even when a later job covers docs: putting one off is a Question.
  A criterion that limits which files change must allow them.
```

## Result
keep: 3 runs counted (004-two-session-tests, 005-docs-release-3-8-1, 006-port-corrupt-ports-json); case 001 recurred in none. Average rounds 1.3 → 1.0, escalations 1 → 0 against the 3 runs before. The evidence is thin: no run added a kit file, 004 needed no docs and 005 was the docs job itself. 006 is the best test: its spec required the docs line and `VERSION` bump, and its changed-files criterion allowed them. The kit was updated to 3.8.1 between 005 and 006; the rule's text is unchanged in `roles/spec-writer.md`.
