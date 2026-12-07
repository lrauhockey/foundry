# Managing several projects

How to run one foundry for many repos: install it, keep each one up to date from
the main repo, and bring what they learn back.

## How it fits together

```
GitHub foundry (master)
      │  git pull
      ▼
your foundry folder  ──  bin/foundry update ──▶  project A   (commits factory/)
      ▲              ──  bin/foundry update ──▶  project B        │
      │                                                           │ git push / pull
      └───────────────  sync-back.sh  ◀── improvements ──   your teammates
```

Each project holds its own copy of the factory, committed with its code. Nothing
changes in a project until someone runs an update there and commits it.

## Set up once per machine

```bash
git clone https://github.com/lrauhockey/foundry.git
cd foundry
```

Use a full clone, not a shallow one: `adopt` reads the history. You need git and
Python 3 (the Chat tab needs more: see below). Run every command below from this
folder.

## Add a project

| The project | Do this |
| --- | --- |
| Has no factory | `./install.sh /path/to/project`, then fill in its `AGENTS.md` |
| Has a factory but no `factory/.foundry/` | `bin/foundry adopt /path/to/project` |
| Was set up by a teammate and has `factory/.foundry/` | Nothing: `git pull` the project |

Then commit `factory/`, `.claude/`, `.agents/`, `.gitignore` and `AGENTS.md` in
the project. To see how ready it is, run `/assess` there.

## Update from the main repo

1. Update the foundry folder itself, so the `foundry` command is current:
   ```bash
   git pull
   ```
2. See what a project would get. This fetches the master (`origin/main`):
   ```bash
   bin/foundry check /path/to/project
   bin/foundry diff  /path/to/project
   ```
3. Apply it, between jobs, with the project's factory files committed:
   ```bash
   bin/foundry update /path/to/project
   ```
4. In the project, review and commit:
   ```bash
   git add factory .claude .agents
   git commit -m "factory: update from foundry"
   ```
5. Start a new Claude Code or Antigravity session there.

### What the output means

| Line | Meaning |
| --- | --- |
| `add`, `update`, `delete` | What the update will do to that file |
| `← changes gates or tools` | Affects approvals, agents, tools or the playbook: read its diff |
| `keep` | Your version stays |
| `skip` | You removed this file or rule, so it stays removed |
| `CONFLICT` | You and the kit changed the same lines. Nothing is applied |

For a conflict, compare the two, then run the update again with
`--keep <file>` (yours) or `--take <file>` (the kit's). To combine them, take one
and edit the file afterwards.

### When it refuses

| Message | Fix |
| --- | --- |
| `isn't adopted yet` | `bin/foundry adopt /path/to/project` |
| `commit or discard these first` | Commit the project's factory changes |
| `job … is running` | Wait for the job to end |
| `is newer … than origin/main` | The project was updated from a newer foundry: `git pull`, or push the foundry changes it came from |
| `can't fetch from origin` | Go online, or use `--local` |

## Your project list

`install.sh` and `adopt` put a project on your list. For one a teammate set up,
add it yourself. The list is per machine, in `~/.foundry/projects.json`, and is
never committed.

```bash
bin/foundry add    /path/to/project   # put it on the list
bin/foundry remove /path/to/project   # take it off; the project is untouched
bin/foundry projects                  # version, pending changes and assess score
```

## The web interface

```bash
bin/foundry web                 # then open http://127.0.0.1:5190
```

`--port` picks another port. Stop it with ctrl-c.

| On the page | Does |
| --- | --- |
| **Update from** | GitHub main, or the files in this foundry folder |
| **Check for updates** | Fetches from GitHub and compares every project |
| **Pull from GitHub** | Updates the foundry folder itself. Only on `main` with nothing uncommitted; restart the server if the command or page changed |
| **Add project** / **Remove** | Edits your list |
| **Adopt** | For a project with a factory and no `factory/.foundry/` |
| **Review update** | Shows every file, the full diff, and **Keep mine** / **Take the kit's** for conflicts |
| **Apply update** | Enabled once you tick that you've read the changes |

The page changes a project's factory files and nothing else: commit them in the
project yourself. It does not install the factory (use `install.sh`), commit, or
push.

It can rewrite the instructions your agents follow, so it listens only on this
machine, refuses other host names, and needs the token in the page it served.
Don't put it behind a proxy or a shared server: it has no sign-in.

### The Chat tab

Ask about changes and improvements in your own words: "what is waiting to be
approved?", "did rule 004 help?", "what should we fix next?". Setup is in the
[README](../README.md#update-an-installed-repo): a key in `.env` and the SDK in
`venv/`.

A small model rates each question, then one of three answers it:

| Question | Model |
| --- | --- |
| One fact or a short list | Claude Haiku 5.5 |
| Explaining a change or one project | Claude Sonnet 5.5 |
| Comparing, finding causes, advising | Claude Opus 5.5 |

- **It only reads.** It sees `factory/`, `.claude/`, `.agents/` and `AGENTS.md`
  of listed projects, the foundry's `kit/` and `docs/`, and pending updates. It
  never reads `.env` files or your application code, and can't change anything.
- **It leaves your machine.** Your questions and whatever it reads are sent to
  the Claude API. Remove a project from the list to keep it out.
- **It costs money**, billed to your key. A lookup is a fraction of a cent; a
  question that reads many files with Opus can be tens of cents. Each call's
  model, tokens and time are logged in `~/.foundry/chat-usage.jsonl`.
- The conversation is kept only in the open page: reloading clears it.

## Accepting an update

This applies to **Apply update** on the page and to `foundry update`.

### What you are accepting

The factory is a set of written instructions. Accepting an update changes what
your agents are told to do from their next session: how they build, review,
approve and learn. Your application code is never touched. Read the diff as you
would a change to your build pipeline, above all the files marked
**changes gates or tools**.

### A walk through the page

1. **Check for updates.** Each project shows **Up to date**, a number of changes
   waiting, or conflicts.
2. **Review update.** You get the list of files, then the diff. In the diff,
   `-` lines are what you have and `+` lines are what you would get. Nothing has
   changed yet.
3. **Settle any conflicts** (below).
4. Tick **I have read the changes**, then **Apply update**.
5. In the project: `git diff`, then commit `factory/`, `.claude/` and
   `.agents/`.
6. Start a new agent session there.

### What Apply does

- Writes the listed files. Where you and the kit changed **different** lines of a
  file, it holds both.
- Updates the record in `factory/.foundry/`.
- Adds an `update` line to `factory/metrics.jsonl`.

It does not commit or push. Until you commit and push, only your copy has the
update.

### Settling a conflict

A conflict means you and the kit changed the same lines. The choice covers the
**whole file**:

| Choice | Result | What you give up |
| --- | --- | --- |
| **Keep mine** (`--keep`) | Your file stays exactly as it is | All of the kit's changes to that file in this update. You won't be asked about them again |
| **Take the kit's** (`--take`) | The kit's file replaces yours | All your changes to that file, including rules your factory added to it |

To have both, note what the other side changed (the diff, before you apply),
choose one, then edit the file by hand before you commit.

If you take the kit's version of a file that one of your improvements changed,
its record in `factory/improvements/` still says `applied`. Change it to
`reverted`, or put the rule back.

### Rules on trial

A warning such as "004 is still on trial" means your factory is testing one of
its own changes over three runs. You can still update, but you won't know whether
the result came from the rule or the update. Waiting is cleaner.

### Undo

Before you commit, in the project:

```bash
git stash push -u -- factory .claude .agents
```

This sets the update aside, along with any other uncommitted files in those
folders; `git stash pop` brings them back. After you commit, use
`git revert <commit>`. Either way the update is offered again at the next check.

### Not the same as approving an improvement

| | Foundry update | Improvement |
| --- | --- | --- |
| Comes from | The main foundry | This project's own coach or auditor |
| Accept it with | **Apply update** or `foundry update` | `/factory improve approve <id>` in the project |
| Tested | No trial: your reading of the diff is the check | Three runs, then kept or reverted |

## Working as a team

- **One person updates a project** and commits. Everyone else gets it with
  `git pull`, with no foundry commands.
- **A private team foundry** lets you try changes before they are public. Make a
  private repo from a clone of the foundry and have the team clone that one:
  `check` and `update` then follow the team's `main`. To take public changes
  into it:
  ```bash
  git remote add public https://github.com/lrauhockey/foundry.git   # once
  git pull public main
  git push
  ```
- **To try one branch** on one project: `git fetch`, then
  `bin/foundry update <project> --ref origin/<branch>`.

## Bring improvements back

When a project's factory improves itself with `scope: kit`, copy the change into
the foundry:

```bash
./sync-back.sh /path/to/project --dry-run   # what could come back
./sync-back.sh /path/to/project             # review each diff and choose
```

- `behind the template, skipped`: the project is just out of date. Update it.
- `changed both here and in the repo`: copy the wanted lines across by hand.

**The public foundry is public.** Read every diff for project names, business
rules and secrets before you commit, and note what came back in
[IMPROVEMENTS.md](IMPROVEMENTS.md). Then run `tests/test-scripts.sh`, commit,
push, and update the other projects with the steps above.

## Not built yet

- Sending cleaned feedback from a project to the foundry.
- Merging duplicate feedback from several projects, and promoting it.
- A shared view across teammates' machines: each person's list is their own.
