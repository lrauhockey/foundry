---
name: empirical-research
description: Evaluate a new ask, refactor, or idea against Foundry's design principles, project goals, and existing skills, using repo evidence rather than speculation. Use when the user proposes a feature, a factory change, a process idea, or asks whether something is worth doing. Run /design-principles and /project-goals first if they are not already in context.
---

# Empirical research

Starter draft for the owner to flesh out. A new ask is not accepted because
it sounds right. It is accepted, narrowed, or declined because a check on
this repo — a test, a command, a prototype, a metric, or a cited file —
supports that verdict.

This is the same habit the factory already uses: the spec-writer runs an
experiment instead of asking; the builder reproduces a finding before
fixing it; a repeated miss triggers a premise check; the coach keeps a
change only after a 3-run trial; the auditor grades `unproven` when there
is no positive evidence.

**Owner:** tighten the verdict rules and the minimum evidence once you have
seen a few of these reports. Until then, follow the workflow below and
label any skipped check.

## When to run

- A feature request, refactor, or "should we…?" about Foundry, the kit, the
  CLI, the web UI, docs, or this repo's own factory.
- A proposal to add a role, skill, lesson, principle, or prompt sentence.
- A disagreement that a command or a file can settle.

Skip a long write-up for a one-line docs typo. Still run the relevant test
if the typo is in a command or a score table.

## Workflow

Do these in order. Do not start coding in this skill unless the user also
asked you to implement.

### 1. Restate the ask

In your own words: the problem, the proposed change, and what "done" would
look like. If the restatement is wrong, the rest of the research is wasted.

### 2. Read the standing instructions

Read, do not recall:

- `/design-principles` (`.agents/skills/design-principles/SKILL.md` or
  `.claude/skills/design-principles/SKILL.md`)
- `/project-goals` (same folders)
- `AGENTS.md`
- Existing skills the ask would touch: `/factory`, `/assess`, and any
  `factory/skills/*.md`
- The kit or doc files the ask names

List the principles and goals that apply. If the ask violates a principle,
say so before designing a workaround.

### 3. Gather repo evidence

Search before you open. Prefer primary sources:

| Question | Where to look |
| --- | --- |
| What ships to users? | `kit/`, `install.sh`, `bin/foundry`, `VERSION` |
| What does this repo's factory believe? | root `factory/`, `factory/metrics.jsonl`, latest `factory/audits/` |
| What already failed? | `factory/answer-key/cases/`, `docs/IMPROVEMENTS.md`, `docs/GOLDEN-TEST.md` |
| What is already specified? | `README.md`, `FoundryDetails.md`, `docs/` |
| What do the tests already lock? | `tests/test-scripts.sh`, `tests/test_web.py` |
| What do the numbers say? | `python3 factory/report.py prompts`, `trial`, `timing`, `digest`, `followup` |

Write down the paths and the facts. "I think the playbook says" is not
evidence.

### 4. Turn the ask into a checkable claim

Write one or more claims of the form: *If we do X, then check C will show
Y.* Each claim needs a command, a fixture, a prototype, or a file
assertion. If you cannot name C, the ask is not ready to build.

Match the check to the subsystem in `/project-goals`. Examples:

- Kit or install change → `bash tests/test-scripts.sh`
- Web or CLI change → `venv/bin/python tests/test_web.py` plus the script
  tests
- Reviewer or proof-format change → `python3 factory/findings.py` and, for
  a trim, the golden test
- Prompt growth → `python3 factory/report.py prompts`
- Readiness or docs-only claim → `/assess` or a docs grep, not a vibe

### 5. Run the check

Run it. Record the command and the relevant output. If the check needs a
throwaway repo, use `mktemp -d` and do not touch the user's project list
(`FOUNDRY_HOME` in the script tests already isolates this).

If a check cannot run here (no browser, no second tool, no live job), say
`unproven` and name the check that would settle it. Do not upgrade
`unproven` to `pass`.

A prototype is allowed when the design is novel: the smallest script or
markdown spike that answers the claim, kept outside the tree or on a
throwaway branch. Do not leave the spike in `kit/` as if it were the
product.

### 6. Premise check

If the first explanation fails, do not try a third guess. Write:

- what you assumed
- the experiment that tests that assumption
- what the experiment showed
- the cause that evidence now points to

This is the same rule the builder uses when a finding survives a fix.

### 7. Verdict

Pick one:

- **Do it.** Principles allow it, a goal needs it, and the check can pass.
  Name the smallest change and the checks that will prove it.
- **Do a narrower thing.** The ask is right, the proposed shape is not.
  Say what to drop.
- **Do not do it.** It fights a principle, misses every goal, duplicates an
  existing skill or script, or the check already shows it fails.
- **Owner decision.** Product, schema, new dependency, security, deploy, or
  a `calibrate` bar only the owner can set. Recommend one option and the
  evidence behind it. Do not stall on a question a run can answer.

### 8. Report

Use this shape:

```markdown
## Ask
<restatement>

## Principles and goals
- <principle>: <how it applies>
- <goal / subsystem>: <check>

## Evidence
- <path or command>: <fact>

## Checks run
- `<command>` → <result>

## Verdict
Do it | narrower | do not | owner decision
<smallests change, or why not>

## Unproven
<checks not run, and what would run them>

## Owner calibrate
<any bar or principle this ask showed is underspecified>
```

Keep the report short. Quote the few lines that matter.

## Existing skills this workflow must not ignore

- `/factory` and `/assess` are the product entry points. A research
  conclusion that changes how they load must update both skill folders and
  the OpenCode commands, in `kit/` if the change ships.
- Installed `factory/principles/` still apply to code the factory builds.
- Project-local skills live only in this repo. Do not copy them into `kit/`
  unless the owner decides every installed factory should carry them.

## Anti-patterns

- Accepting an ask because a similar product has the feature.
- Citing a principle without a decision it changed.
- Treating a passing compile, a quiet review, or "the tests I would write"
  as proof.
- Asking the owner a question a command can answer.
- Expanding research into an unsolicited rewrite.
- Adding a new skill or lesson when a test or `check:` would enforce the
  same rule.

## Owner: calibrate

- Whether every non-trivial ask needs this written report, or only asks
  that change kit behaviour, gates, or goals.
- The minimum checks for a "do it" verdict (today: at least one executed
  command or a cited failing test).
- Whether research reports should be stored under `factory/` or only
  answered in the session.
- How this skill should interact with `/factory plan` when the ask is
  larger than one job.
