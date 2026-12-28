status: applied
target: factory/roles/reviewer-docs.md
scope: kit
measure: edited_after
source: auditor
applied_after: 006-port-corrupt-ports-json

## Why
003-free-port-check added `port.py` and changed what `port_base` does. The docs
review searched only `README.md docs/*.md`, in both rounds, and passed round 2.
At the merge (308f1f0) `FoundryDetails.md` still had the old `port_base` row
(line 392) and a kit file list naming `scope.py` but not `port.py` (line 458).
Both were fixed in 2e534f1, outside any job, 29 minutes after the merge. AGENTS.md doesn't list
`FoundryDetails.md`, and a search for the new name can't find a list that lacks
it; a search for a neighbour (`scope.py`, `port_base`) does. Case 001's check
looks only at `README.md` and `docs/IMPROVEMENTS.md`, so it passes this mistake.

## Expected effect
Over the next 3 runs, no doc is corrected by hand after a merge because it lacked
a new file or setting. Cost: one or two more searches per docs review. The
`edited_after` figure only sees files the job itself changed, so also look for docs
commits outside jobs when judging this.

## Change
### Replace
```
  the docs that the diff made false. Search the docs for the names the diff
  changed.
```
### With
```
  the docs that the diff made false. Search every doc in the repo, not only the
  ones AGENTS.md lists, for the names the diff changed. For a new file or setting,
  also search for its neighbours' names: a list or table with them needs it too.
```
