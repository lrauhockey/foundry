# Backlog

`/factory next` builds the first unchecked item that is ready, and checks it off
with its job id. Add one checkbox line per item: either a plain feature, or a
user story written as
`S02 Ledger (story: factory/stories/S02-ledger.md; after: S01)`.

User feedback: two sessions with different slugs (004-a, 004-b) can both claim
number 004, so their ports (base + 10n) and browser sessions collide.

- [x] P01 Claim the job number itself: before making the job folder, `mkdir factory/jobs/.claim-<NNN>` (no -p); if it fails, try the next number (playbook "/factory <feature>" step 1) → 001-claim-job-number
- [x] P02 Number scan counts job folders and `.claim-*` folders, so a number mid-claim is never reused (after: P01) → 002-number-scan-claims
- [x] P03 Free-port check: before a builder or reviewer starts a dev server, confirm the port is free; if not, take the next free port in the job's block and record it in job.json (after: P02) → 003-free-port-check
- [x] P04 Tests: two simulated sessions with different slugs and the same number get different numbers; a held port is skipped (after: P03) → 004-two-session-tests
- [x] P05 Docs and release: playbook Parallel jobs section, README, IMPROVEMENTS note, VERSION 3.8.1, deck line (after: P04) → 005-docs-release-3-8-1
