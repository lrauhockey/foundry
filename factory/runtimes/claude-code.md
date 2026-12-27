# Claude Code

Use subagents, with these specifics instead of the general prompt.

- **Running a role** means spawning the subagent of the same name with the Agent
  tool (`subagent_type: "<role>"`) and the prompt the playbook gives. Each reads
  its own `factory/roles/<role>.md`.
- **Builder**: spawn it with the name `builder-<job-id>`. To resume it, send the
  playbook's resume message with `SendMessage` to `builder-<job-id>`. For a
  rework, spawn a fresh one with the same name.
- **Models**: if `role_models` in `factory/config.json` names the role, pass
  that as the Agent tool's `model` (`sonnet`, `opus`, `haiku`, or a full model
  id), which overrides the `model:` in `.claude/agents/<role>.md`. Without an
  entry the agent file's model applies.
- **Added agents**: if there is no subagent with a role's name yet, spawn a
  general-purpose one and tell it to read and follow `factory/roles/<role>.md`.
- **Review round**: spawn all reviewers **in one message**, so they run in
  parallel.
- **Coach**: spawn `coach` once per run, at **Run ends**, after the metrics line
  is written.
  Spawn it with `run_in_background: true`, tell the user the result first, and do
  the rest of **Run ends** (metrics-based follow-up already done, then audit,
  level, commit) when its completion notice arrives.
