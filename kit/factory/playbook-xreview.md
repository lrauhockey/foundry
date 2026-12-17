# Reviewers in another tool, models, and `/factory tools` and `/factory models`

Read from `factory/playbook.md`, which sends you here only when it is needed.

## Reviewers from another tool

A reviewer only reads the worktree and writes one review file, so it can run in
a different coding tool than the one building. `review_tool` is the tool for
every reviewer (`same` means this session's own tool); `reviewers` overrides it
per reviewer by short name, for example `{"code": "antigravity"}`. A reviewer
not mentioned runs in your own tool.

A tool may carry a model, as `tool:model`, such as `antigravity:gemini-4-neon-high`;
without one the tool uses its own default. A reviewer may also name a **panel**,
a list of tools, such as `{"code": ["claude-code", "antigravity:gemini-4-neon-high"]}`.
Every member reviews the same change alone, and all of their reviews count.

For a reviewer (or panel member) set to another tool, instead of running the
role yourself, run:

```bash
python3 factory/xreview.py review <tool[:model]> reviewer-<name> --worktree <worktree> \
  --job <repo>/factory/jobs/<job-id> --round N --base <base> [--port <port>] [--name <tool>]
```

(run from `<repo>`; add `--extra "<skills sentence>"` if the role names skills).
It starts that tool's CLI in the worktree, saves its review as the usual
`round-N/review-<name>.md` and prints the verdict. Run these alongside the
other reviewers, then treat the file exactly like any other.

**A panel.** Treat each member as its own reviewer. The member that runs in
your own tool (`same` or your own tool's id) writes `review-<name>.md` as
usual. Every other member runs through `xreview.py` with `--name <tool>` and
writes `review-<name>-<tool>.md`. In `job.json` each member is its own key in
`reviews`, `changes` and `reviewer_tools`: `<name>` for the first and
`<name>@<tool>` for the rest. The round waits for every member's file. A
reviewer is CHANGES if any member returned CHANGES; the builder reads every
file. A finding two members raise independently is stronger evidence: say so
when you resume the builder.

**If it exits non-zero** (not installed, not signed in, timed out, no verdict,
no way to choose that model, or it changed the worktree), do not skip the review
and do not pass it. Run that reviewer (or that panel member) yourself, in your own
tool, as usual, then:

- append the reviewer's key (`code`, or `code@antigravity`) to `review_fallbacks` in `job.json`,
- log it: `python3 factory/activity.py <job folder> reviewer-<name> <your tool> fallback "<reason>"`,
- tell the user, in one line, which reviewer fell back and why.

The reviewing tool for each reviewer is recorded in `reviewer_tools` in
`job.json` (a fallback records your own tool).

## Models

Each role runs on its tool's default model unless you choose otherwise.
`role_models` in `factory/config.json` maps a role to a model, for example
`{"builder": "opus", "reviewer-ux": "sonnet"}`. Only Claude Code can honour it:
when you start that role, pass the model to the subagent, which overrides the
model in `.claude/agents/`. In any other tool, ignore `role_models`, and tell the
user once, in one line, that it only applies in Claude Code. A reviewer sent to
another tool takes its model from its `tool:model`, not from `role_models`.


## /factory tools

Run `python3 factory/xreview.py tools` and show the user its output: which
coding-tool CLIs are installed here. With `--probe` it also asks each to answer
`OK` (slow, uses each account). Then say which tool each reviewer will use
under the current `review_tool` and `reviewers`, and how to change it in
`factory/config.json`. Change nothing yourself.

## /factory models

Show, and only if the user asks, change which model each role uses.

1. Read `factory/config.json`. For each role (`spec-writer`, `builder`,
   `reviewer-security`, `reviewer-ux`, `reviewer-ui`, `reviewer-code`,
   `approver`, `coach`, `auditor`) say the tool and model it will use: a reviewer
   from `reviewers` / `review_tool` runs in that tool and model, a role in
   `role_models` runs on that model (Claude Code only), anything else uses your
   tool's default.
2. Run `python3 factory/xreview.py models` and show which models each installed
   tool can name (Antigravity lists its own; for the others the user names one).
3. To change something, the user says what. Check the name against that list
   (never invent a model name), then edit `factory/config.json`:
   `role_models`, or a `tool:model` in `reviewers` or `review_tool`. Show the
   change. Don't commit it.

