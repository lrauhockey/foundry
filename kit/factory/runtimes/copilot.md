# GitHub Copilot

Use subagents: delegate each role to a general-purpose agent. In an editor with
no subagents, play the roles yourself.

- A subagent can't ask the user anything. Questions go through the playbook's
  **Question gate**, from you.
- If the worktree folder is blocked, ask the user to run
  `/add-dir ../<name>-factory`.
