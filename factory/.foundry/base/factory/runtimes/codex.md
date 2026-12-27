# OpenAI Codex

Use subagents: spawn `worker` agents. Reviewers can run in parallel.

- The default sandbox keeps `.git` and `.agents` read-only and limits writes to
  the repo. Expect to ask for approval for `git worktree`, commits and merges,
  and for changes under `.agents/`. The worktree folder `../<name>-factory`
  needs to be writable: `codex --add-dir ../<name>-factory`.
