# Improvements: `/factory improve`, apply, revert and commit

Read from `factory/playbook.md`, which sends you here only when it is needed.

## /factory improve

The factory's changes to itself. Each improvement is one file in
`factory/improvements/` with a `status:` line: `note`, `drafted`, `proposed`,
`applied`, `rejected`, `revert-proposed` or `reverted`.

- **`/factory improve`**: list improvements that are `proposed` or
  `revert-proposed` with their `target:` or `adds:`, `scope:` and `## Why`, then the last
  five `applied` ones with their `## Result` if any. Then run
  `python3 factory/report.py trial` and print it: for each applied improvement
  still being judged, how many of its 3 runs are in, and rounds, reworks,
  escalations, recurred cases and hand edits before and after.
- **`/factory improve approve <id>`**: **Improve: apply**.
- **`/factory improve reject <id>`**: set `status: rejected`, then
  **Improve: commit** with message `factory: reject improvement <id>`.
- **`/factory improve revert <id>`**: **Improve: revert**.
- **`/factory improve note "<text>"`** (level 1, or any level): write
  `factory/improvements/<NNN>-note.md` with `status: note`, `source: human`
  and the text verbatim under `## Note`. Run `coach` with the prompt
  `Main checkout: <repo>. Human note: improvements/<NNN>-note.md.` It drafts a
  proposal from it. The human asked for this change, so **Improve: apply** the
  new proposal straight away and show the user what changed.

`<id>` is the improvement's number or file name.

### Improve: apply

Only one applied improvement may be waiting to be judged (`status: applied` and
no `## Result`), so each result can be traced to one change. If another is
waiting, name it, leave this one queued and stop. A human note's proposal is
the exception: apply it anyway.

1. Read the improvement. Its `## Change` names a `### Replace` block (exact
   text that must occur once in `target:`) and a `### With` block. With no
   Replace block, append the With text to the end of the target.
   If the Replace text doesn't occur exactly once, set nothing, tell the user
   the proposal no longer applies, and stop.
   Then run `python3 factory/report.py check factory/improvements/<id>.md`. If it
   prints `REFUSED` (the change would grow a file past its word budget), set
   nothing, tell the user, and leave the improvement `proposed`: the coach must
   propose it again so that it replaces existing text with shorter text. A human who
   wants the change as it is may run `python3 factory/report.py budget --set` to
   accept the new size, then approve again.
   A proposal with `kind: new-lesson`, `new-agent` or `new-skill` has
   `### New file: <path>` blocks instead. Each path must also be an `adds:` line, sit in
   `factory/lessons/`, `factory/roles/`, `factory/skills/` or `.claude/agents/`,
   and not exist yet;
   otherwise change nothing, tell the user, and stop.
2. Make the edit to the target, or create every new file. Set `status: applied` and `applied_after:` to
   the job id of the newest run line (one without `event`) in `metrics.jsonl`.
   Run `python3 factory/report.py budget --ratchet`, so a file that got smaller
   keeps the lower budget.
3. **Improve: commit** with message `factory: improvement <id>`.

### Improve: revert

Apply the change the other way round: replace the With text with the Replace
text (or delete the appended With text). For a new lesson, agent or skill, delete
the files in its `adds:` lines. An old record may target `factory/lessons.md`,
which is now one file per rule: delete the file in `factory/lessons/` that holds
its With text. Set `status: reverted`, then
**Improve: commit** with message `factory: revert improvement <id>`.

### Improve: commit

The main checkout must be on `<base>`. Commit only the target file (or every
`adds:` file) and the improvement file, by explicit path:
`git add -- <target> <improvement file> && git commit -m "<message>" -- <target> <improvement file>`
(for a human note, add the note file too). Add `factory/prompt-budget.json` when it changed. Never commit
anything else, and never push. If not on `<base>`, make no commit and tell the
user which files changed.

Improvements with `scope: kit` also belong in the factory template. Remind the
user that `sync-back.sh <this repo>`, run from the template, copies them back.


## /factory review

The weekly review. Foundry never runs it on a timer; the user types it, or sets
a schedule that types it. No model is needed.

1. Run `python3 factory/report.py followup` (so recent merges are counted), then
   `python3 factory/report.py digest` (`--days N` for another period; default 7).
   Print the digest as it is. It has a **Prompt weight** section: words held by the
   agent and skill files, growth, files over budget, stale references. For the
   per-file table run `python3 factory/report.py prompts`. If it says nothing needs to change, say so and stop.
2. It shows at most 3 proposed changes, each with the old line and the new line.
   One waiting 5 or more runs is marked; ask the user to approve or reject it.
   Act only on what the user answers: `approve <id>`, `reject <id>` and `revert
   <id>` are the **/factory improve** commands, whatever the level.
3. **Archive.** For an answer-key case the digest lists as unused, only when the
   user says `/factory review archive <id>`: run `python3 factory/report.py archive
   <id>`, then commit by explicit path in the main checkout, on `<base>` only:
   `git commit -m "factory: archive case <id>" -- <old path> <new path>`. The case
   moves to `factory/answer-key/archive/`; it is never deleted, and `run.sh` does
   not read the archive. Moving it back restores it.
4. Commit `factory/metrics.jsonl` if the follow-up changed it:
   `git add -- factory/metrics.jsonl && git commit -m "factory: follow-up" -- factory/metrics.jsonl`.
   Never push.
