# Claude Code

Use subagents, with these specifics instead of the general prompt.

- **Running a role** means spawning the subagent of the same name with the Agent
  tool (`subagent_type: "<role>"`) and the prompt the playbook gives. Each reads
  its own `factory/roles/<role>.md`.
- **Builder**: spawn it with the name `builder-<job-id>`. To resume it, send the
  playbook's resume message with `SendMessage` to `builder-<job-id>`. For a
  rework, spawn a fresh one with the same name.
- **Added agents**: if there is no subagent with a role's name yet, spawn a
  general-purpose one and tell it to read and follow `factory/roles/<role>.md`.
- **Review round**: spawn all reviewers **in one message**, so they run in
  parallel.
- **Coach**: spawn `coach` once per run, at **Run ends**, after the metrics line
  is written.
