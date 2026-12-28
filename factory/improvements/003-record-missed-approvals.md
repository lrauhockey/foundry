status: proposed
target: factory/playbook.md
scope: kit
measure: escalated runs whose job is merged but have no "approved" line in metrics.jsonl (1 of 1 today)
source: auditor
applied_after:

## Why
003-free-port-check ended `needs-human`, was merged later (308f1f0), and its
`job.json` says `merged`. `metrics.jsonl` has no `"event":"approved"` line for it,
though **/factory approve** asks for one. The coach uses those lines to find
escalations the user approves unchanged, so the only escalation so far can't be
counted. The rule existed and was skipped, so this adds a catch-up step at the
next run instead of repeating it. The playbook is protected: this waits for the human.

## Expected effect
After the next run, every escalated job that was merged as it was has an
`approved` line, starting with 003. Cost: one look at `metrics.jsonl` per run.

## Change
### Replace
```
   code. Print any line it outputs. The coach reads these lines. If
```
### With
```
   code. Print any line it outputs. The coach reads these lines. Then, for each job
   whose newest run line has `ended` `needs-human` but whose `job.json` says
   `merged`, append the `approved` line from **/factory approve** if it is missing. If
```
