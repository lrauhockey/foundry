# Running roles, in any tool

Your tool's file in this folder says which way to use and what differs.

## With subagents

Use this when your tool can start an agent with its own context that can read
files, run commands and write files.

- **Running a role**: start a general-purpose subagent with the prompt
  `Read <repo>/factory/roles/<role>.md in full and follow it exactly; those are
  your instructions.` followed by the prompt the playbook gives. Then check the
  file it should have written exists.
- **Review round**: start all reviewers together if your tool runs subagents in
  parallel, else one after another. Wait for all of them.
- **Resuming the builder**: send the playbook's resume message to the same
  subagent. If your tool can't message a finished one, start a new builder with
  that message, telling it to read `build.md` and the round's reviews first.
- If subagents are unavailable, or one can't run commands or write files, play
  the roles yourself instead. Say that you are doing so.

## Playing the roles yourself

1. Say `▶ <role>` so the user can follow along.
2. Read `factory/roles/<role>.md` in full. For as long as you play the role,
   those are your only instructions, and the playbook's prompt is your input.
3. Do exactly what it says and write exactly the file it says, then check the
   file exists and its first line is what the playbook expects.
4. Step back out to orchestrator and continue the playbook.

Stay honest across roles. When you review or approve, judge only from the files,
the diff and what you run or see, as if someone else built it. When you build,
don't soften the work to get past the review you know is coming. Run reviewers
in this order: security, ux, ui, code, then any added ones, and write each
verdict to `job.json` as soon as its file exists. To resume the builder, play it
again, re-reading `build.md` and the round's reviews first.

## Always

- **Shell**: run every command for the job from its worktree
  (`cd <worktree> && …`); you stay in the main checkout.
- **Browser**: roles use `agent-browser`. Without it, use your tool's browser if
  it has one, on the role's port, without signing in or submitting forms. With
  neither, the role writes `Browser: unavailable`. For a visible change the
  job then stops for you (install a browser, or approve without the check),
  because a review that only read the diff proves nothing about the page.
- **Permissions**: the job's worktree is a folder beside the repo, and jobs
  commit with git. If your tool blocks either, ask the user. Never turn off a
  sandbox or approval setting yourself.

## Never ask to continue

Don't end a turn with "should I continue?" or "want me to…?". If the playbook
doesn't list a stop for this step (**When you may stop**), take the recommended
path and go on. A role that can't ask the user records its choice in its file.

## Models

`role_models` in `factory/config.json` picks a model per role, but only Claude
Code can honour it. In any other tool each role runs on the session's model,
so a weak model there means weak reviews. A reviewer sent to another tool names
its model as `tool:model` (`/factory models` lists what each tool offers).

## Reviewers from another tool

A reviewer can run in a different tool than the builder (`review_tool` and
`reviewers` in `factory/config.json`). `factory/xreview.py` starts that tool's
one-shot CLI. Every tool you can use as the other side needs its CLI on `PATH`
and a sign-in done once by hand. The playbook says what to do when it fails.
