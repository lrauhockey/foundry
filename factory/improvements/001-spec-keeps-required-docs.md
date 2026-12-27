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
