# The web interface

A page for your whole project list: see which factories are behind, review and
apply updates, and ask questions about what they have changed and learned. It
works on this machine, and on your phone through Tailscale.

## Start it

From the foundry folder:

```bash
bin/foundry web                 # then open http://127.0.0.1:5190
```

`--port` picks another port. Stop it with ctrl-c. The page itself needs only git
and Python 3. The Chat tab needs a Claude API key and the SDK, set up once:

```bash
cp .env.example .env      # then put your key after CLAUDE_API_KEY=
python3 -m venv venv && venv/bin/pip install -r web/requirements.txt
bin/foundry web           # uses venv/ when it exists
```

`.env` is ignored by git. Keep it that way: this repo is public.

Restart the server after you change or pull `bin/foundry` or `web/`, then reload
the page.

## The top bar

| Control | Does |
| --- | --- |
| **Update from** | What projects are compared with: **GitHub main**, or **this folder** (the files in your checkout, including unpushed work) |
| **Check for updates** | Fetches from GitHub and compares every project |

Both apply to the Projects and Chat tabs.

## Projects tab

**This foundry** shows the version of your checkout and how it compares with
GitHub. **Pull from GitHub** works only when you are behind, on `main`, with
nothing uncommitted.

**Projects** is your list, one row each: factory version, status, assess score
(from `/assess`) and rules on trial. To add one, type its folder and choose
**Add project**. The list is the same one `bin/foundry projects` shows.

| Status | Meaning | What to do |
| --- | --- | --- |
| **Up to date** | Nothing to apply | Nothing |
| **N changes waiting** | An update is available | **Review update** |
| **N conflicts** | You and the kit changed the same lines | **Review update**, then settle each file |
| **Not adopted** | Has a factory but no record of what was installed | **Adopt**, then commit `factory/.foundry/` in the project |
| **Can't update** | The line below says why | Follow it |
| **No factory** | The folder has none, or has moved | `./install.sh /path/to/project`, or **Remove** |
| **Unknown** | Nothing to compare with, usually offline | Set **Update from** to **this folder** |

**Remove** takes a project off your list and leaves the project untouched.

### Apply an update

1. **Review update** lists every file and shows the diff. In the diff, `-` lines
   are what you have and `+` lines are what you would get. Nothing has changed
   yet. Read the files marked **changes gates or tools** with care.
2. For each conflict choose **Keep mine** or **Take the kit's**. The choice
   covers the whole file.
3. Tick **I have read the changes**, then **Apply update**.
4. In the project: `git diff`, commit `factory/`, `.claude/`, `.agents/` and `.opencode/commands/`, and
   start a new agent session.

The page changes a project's factory files and nothing else. It does not install
the factory, commit or push. If the files change between your review and
**Apply update**, it asks you to review again.

What you are accepting, what each conflict choice gives up and how to undo are in
[Accepting an update](MULTIPLE-PROJECTS.md#accepting-an-update).

## Chat tab

Ask in your own words: "what is waiting to be approved?", "did rule 004 help?",
"what should we fix next?". Enter sends; Shift+Enter adds a line.

A small model rates each question, then one of three answers it:

| Question | Model |
| --- | --- |
| One fact or a short list | Claude Haiku 5.5 |
| Explaining a change or one project | Claude Sonnet 5.5 |
| Comparing, finding causes, advising | Claude Opus 5.5 |

Each answer shows the model used, a `read:` line for everything it looked up, the
answer, and the tokens it took. Follow-up questions work; **Clear** starts again
and stops an answer in progress.

A deep question can take a minute. The server works it out on its own, so you can
lock your phone or switch apps: the page collects the answer when you return,
showing "connection lost, reconnecting…" if it has to.

- **It only reads.** It sees `factory/`, `.claude/`, `.agents/`, `.opencode/commands/` and `AGENTS.md`
  of listed projects, the foundry's `README.md`, `VERSION`, `kit/` and `docs/`,
  and pending updates. It never reads `.env` files or your application code, and
  can't change anything.
- **It leaves your machine.** Your questions and whatever it reads are sent to
  the Claude API. Remove a project from the list to keep it out.
- **It costs money**, billed to your key. A lookup is a fraction of a cent; a
  question that reads many files with Opus can cost close to a dollar. Each
  call's model, tokens and time are logged in `~/.foundry/chat-usage.jsonl`.
- The conversation is kept only in the open page. Reloading clears it, and a
  phone browser may reload a page you left for a while.

## From your phone or another computer (Tailscale)

You need Tailscale on this machine and on the device, and HTTPS certificates
turned on for your tailnet.

1. In `.env`, set the address and the one Tailscale sign-in allowed in:
   ```bash
   FOUNDRY_WEB_HOST=my-mac.my-tailnet.ts.net:8444
   FOUNDRY_WEB_USER=me@example.com
   ```
2. Start the page and leave it running:
   ```bash
   mkdir -p ~/.foundry
   nohup bin/foundry web > ~/.foundry/web.log 2>&1 &
   ```
3. Once, tell Tailscale to serve it:
   ```bash
   tailscale serve --bg --https=8444 http://127.0.0.1:5190
   ```
   With the Mac app and no `tailscale` command, use
   `/Applications/Tailscale.app/Contents/MacOS/Tailscale` in its place.

Then open `https://<that address>` on a device on your tailnet. Port 8444 is an
example: pick one that `tailscale serve status` doesn't already use.

- **After a reboot**, repeat step 2. The Tailscale setting stays.
- **To stop**: `tailscale serve --https=8444 off`, and `pkill -f "foundry web"`.
- **Never use `tailscale funnel`**, which would put the page on the public
  internet.

## Jobs tab: who is doing what

The **Jobs** tab lists each project's newest jobs and refreshes every few
seconds, so you can watch a job from your phone:

- the job's stage and round, and which tool built it,
- **now**: each role currently running and the tool it is running in,
- each reviewer's verdict and the tool (and model) that wrote it; a panel shows
  one line per member, such as `code@antigravity`; a warning mark means it
  fell back to the building tool because the other tool failed,
- a timeline of roles starting, ending, failing and falling back.

The tab title shows how many roles are running across all projects. It only
reads files in `factory/jobs/`, nothing is run from it. The roles' lines come
from `factory/activity.py`, which the factory's playbook has the orchestrator
call. A job from an older install has no timeline until it is updated.
How to send a reviewer to another tool: [TOOLS.md](TOOLS.md#review-in-a-different-tool).

## Safety

The page can rewrite the instructions your agents follow. So it listens only on
this machine, refuses other host names, and takes requests only with the token in
the page it served. Through `tailscale serve` it answers only the sign-in in
`.env`. It has no password of its own, so don't put it behind any other proxy.

## When something is wrong

| You see | Fix |
| --- | --- |
| `The server is not running` | Start it again: `bin/foundry web` |
| `can't use port 5190` | It may already be running. If not, use `--port` |
| `reload the page` | The server restarted: reload |
| `not allowed from here` | Check both settings in `.env` against the address you opened and your Tailscale sign-in, then restart the server |
| The address doesn't open on your phone | Check Tailscale is connected on both devices, the server is running, and `tailscale serve status` lists the port |
| `Chat needs the Claude SDK` | Run the two `venv` commands above and restart |
| `Add CLAUDE_API_KEY=...` | Put your key in `.env` |
| `The API rejected the key` | Replace the key in `.env` |
| `that answer is gone` | The server restarted while answering: ask again |

For messages about a project or an update, see
[When it refuses](MULTIPLE-PROJECTS.md#when-it-refuses).
