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
Python 3. Run every command below from this folder.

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
