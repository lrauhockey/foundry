status: proposed
kind: trim
target: factory/roles/builder.md
scope: kit
source: auditor
applied_after:

## Why
The builder file is 1132 words and the longest-running role reads it in every job.
It gives the three reasons for `STATUS: BLOCKED` twice, in almost the same words.

## Expected effect
Same behaviour with fewer words. Rounds, escalations and recurred cases don't get worse
over the next 3 runs.

## Change
### Replace
```
continue. Stop only with `STATUS: BLOCKED` when the spec contradicts itself,
needs a decision only a human can make, or the environment fails.
```
### With
```
continue. Stop only with `STATUS: BLOCKED`, for the reasons under **Write build.md**.
```

## Cut list
- The list of reasons for BLOCKED under "Never ask to continue". Covered by the last
  paragraph of the same file, which gives the same three reasons and stays. Searched
  `BLOCKED` in `factory/improvements/`, `factory/answer-key/cases/`,
  `factory/metrics.jsonl` and `factory/jobs/`: no match. No gate changes.
