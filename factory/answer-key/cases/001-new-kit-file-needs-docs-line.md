stage: spec
source: 003-free-port-check round-1/review-docs.md, finding 1; decision.md (criterion 11)
check: base=$(git merge-base main HEAD) && { [ -z "$(git diff --diff-filter=A --name-only "$base" HEAD -- kit/factory)" ] || [ -n "$(git diff --name-only "$base" HEAD -- README.md docs/IMPROVEMENTS.md)" ] || { echo "new file in kit/factory but no README.md or docs/IMPROVEMENTS.md line (AGENTS.md)"; exit 1; }; }
enforced_by: check

## Symptom
The spec put off something the project docs require with the change (here, the
README or `docs/IMPROVEMENTS.md` line for a new kit file) because a later backlog
job covers docs. It recorded that as an Assumption instead of a Question, and
wrote a "only these files change" criterion that forbade the required edit. A
reviewer then rightly asked for it, so no build could satisfy both, and the job
was escalated.

## How to catch it
The check fails when a branch adds a file under `kit/factory/` and changes neither
`README.md` nor `docs/IMPROVEMENTS.md`. It can't see whether the changed line is
about the new file; the docs reviewer reads that.

When writing the spec, compare Out of scope, Assumptions and any criterion that
limits the changed files with the AGENTS.md conventions. What AGENTS.md requires
with the change is a requirement and its files are on the list. A backlog item
for later docs does not waive it: to put it off, ask under Questions.

`design` and `types` don't apply: this is a rule about which files change together.
