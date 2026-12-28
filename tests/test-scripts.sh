#!/usr/bin/env bash
# Tests for install.sh, sync-back.sh and answer-key/run.sh. Run: tests/test-scripts.sh
set -uo pipefail

here="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"
web_pid=""
hold_pid=""
trap 'kill $web_pid $hold_pid 2>/dev/null; rm -rf "$tmp"' EXIT
export FOUNDRY_HOME="$tmp/home"   # never touch the real project list
fails=0
ok()   { echo "ok   $1"; }
bad()  { echo "FAIL $1"; fails=$((fails + 1)); }
check() { if eval "$2"; then ok "$1"; else bad "$1"; fi; }

# A throwaway target repo on main.
repo="$tmp/app"
mkdir -p "$repo" && git -C "$repo" init -q -b main
echo "node_modules/" > "$repo/.gitignore"
git -C "$repo" add . && git -C "$repo" -c user.email=t@t -c user.name=t commit -qm init

# --- install --------------------------------------------------------------
"$here/install.sh" "$repo" > "$tmp/out1" 2>&1
check "install succeeds" '[ $? -eq 0 ]'
check "playbook installed" '[ -f "$repo/factory/playbook.md" ]'
check "on-demand playbook parts installed" '[ -f "$repo/factory/playbook-xreview.md" ] && [ -f "$repo/factory/playbook-improve.md" ]'
check "claude skill installed" '[ -f "$repo/.claude/skills/factory/SKILL.md" ]'
check "shared skill installed" '[ -f "$repo/.agents/skills/factory/SKILL.md" ]'
# Some tools read both folders, so which one they pick must not matter.
check "both skill folders hold the same skills" 'diff -r "$repo/.claude/skills" "$repo/.agents/skills" >/dev/null'
check "opencode commands installed" '[ -f "$repo/.opencode/commands/factory.md" ] && [ -f "$repo/.opencode/commands/assess.md" ]'
named="$(grep -oE '\| `[a-z-]+` \|$' "$repo/.agents/skills/factory/SKILL.md" | tr -d '|` ' | grep -vxE 'other|runtime')"
check "six tools are named" '[ "$(echo "$named" | wc -l | tr -d " ")" = 6 ]'
check "every tool has its runtime file" '(for r in $named common; do [ -f "$repo/factory/runtimes/$r.md" ] || exit 1; done)'
check "runtime is detected by default" 'grep -q "\"runtime\": \"auto\"" "$repo/factory/config.json"'
check "assess skills and procedure installed" '[ -f "$repo/.claude/skills/assess/SKILL.md" ] && [ -f "$repo/.agents/skills/assess/SKILL.md" ] && [ -f "$repo/factory/assess.md" ]'
check "11 claude agents" '[ "$(ls "$repo/.claude/agents" | wc -l | tr -d " ")" = 11 ]'
check "11 roles" '[ "$(ls "$repo/factory/roles" | wc -l | tr -d " ")" = 11 ]'
check "run.sh executable" '[ -x "$repo/factory/answer-key/run.sh" ]'
check "jobs gitignored" 'grep -qxF "/factory/jobs/" "$repo/.gitignore"'
check "AGENTS.md stub written" '[ -f "$repo/AGENTS.md" ]'
check "fresh install is recorded" '[ -f "$repo/factory/.foundry/lock.json" ]'
check "no base copies the tools would load" '[ -z "$(find "$repo/factory/.foundry" -name .claude -o -name .agents -o -name .opencode)" ] && [ -f "$repo/factory/.foundry/base/_opencode/commands/factory.md" ]'

snapshot() { (cd "$repo" && find . -path ./.git -prune -o -type f -print0 | sort -z | xargs -0 shasum) ; }
snapshot > "$tmp/s1"
"$here/install.sh" "$repo" > "$tmp/out2" 2>&1
snapshot > "$tmp/s2"
check "second install changes nothing" 'cmp -s "$tmp/s1" "$tmp/s2"'
check "gitignore line not duplicated" '[ "$(grep -cxF "/factory/jobs/" "$repo/.gitignore")" = 1 ]'

# --- local changes, --update ---------------------------------------------
echo "- repo rule" >> "$repo/factory/lessons-repo.md"
echo "- kit rule" >> "$repo/factory/roles/reviewer-ui.md"
"$here/install.sh" "$repo" > "$tmp/out3" 2>&1
check "plain install keeps a changed role" 'grep -q "kit rule" "$repo/factory/roles/reviewer-ui.md"'
check "plain install reports it" 'grep -q "keep    factory/roles/reviewer-ui.md" "$tmp/out3"'

# --- sync-back ------------------------------------------------------------
printf 'status: applied\ntarget: factory/roles/reviewer-ui.md\nscope: kit\n' > "$repo/factory/improvements/001-x.md"
"$here/sync-back.sh" "$repo" --dry-run > "$tmp/out4" 2>&1
check "sync-back lists changed role" 'grep -q "== factory/roles/reviewer-ui.md" "$tmp/out4"'
check "sync-back names the improvement" 'grep -q "001-x (kit)" "$tmp/out4"'
check "sync-back skips repo state" '! grep -q "lessons-repo.md" "$tmp/out4"'
check "dry run copies nothing" '! grep -q "kit rule" "$here/kit/factory/roles/reviewer-ui.md"'

# A repo-added skill comes back only when its improvement is kit scope.
echo "used_by: builder" > "$repo/factory/skills/zz-test.md"
printf 'status: applied\nadds: factory/skills/zz-test.md\nscope: repo\n' > "$repo/factory/improvements/002-y.md"
"$here/sync-back.sh" "$repo" --dry-run > "$tmp/out7" 2>&1
check "sync-back skips a repo-scope skill" '! grep -q "zz-test" "$tmp/out7"'
sed -i.bak 's/scope: repo/scope: kit/' "$repo/factory/improvements/002-y.md"
"$here/sync-back.sh" "$repo" --dry-run > "$tmp/out8" 2>&1
check "sync-back lists a new kit skill" 'grep -q "zz-test.md (new)" "$tmp/out8"'
check "dry run adds no file" '[ ! -e "$here/kit/factory/skills/zz-test.md" ]'

git -C "$repo" add -A && git -C "$repo" -c user.email=t@t -c user.name=t commit -qm factory
"$here/install.sh" "$repo" --update > "$tmp/out5" 2>&1 < /dev/null
check "--update keeps a local role change" 'grep -q "kit rule" "$repo/factory/roles/reviewer-ui.md"'
check "--update keeps repo lessons" 'grep -q "repo rule" "$repo/factory/lessons-repo.md"'

# --- foundry update -------------------------------------------------------
# A private copy of the foundry, so the "next release" can be edited freely.
fnd="$tmp/foundry"
mkdir -p "$fnd" && cp -R "$here/bin" "$here/web" "$here/kit" "$here/install.sh" "$here/VERSION" "$here/repo-state.txt" "$fnd/"
g() { git -C "$1" -c user.email=t@t -c user.name=t "${@:2}"; }
git -C "$fnd" init -q -b main && g "$fnd" add -A && g "$fnd" commit -qm v1
app="$tmp/app2"
mkdir -p "$app" && git -C "$app" init -q -b main
"$fnd/install.sh" "$app" > /dev/null 2>&1
g "$app" add -A && g "$app" commit -qm factory
fu() { "$fnd/bin/foundry" "$@" < /dev/null; }
edit() { sed "$1" "$2" > "$tmp/edit" && cp "$tmp/edit" "$2"; }
role="$app/factory/roles/reviewer-code.md"
lesson="$app/factory/lessons/same-check-every-path.md"

fu check "$app" --local > "$tmp/f1" 2>&1
check "new install is up to date" 'grep -q "up to date" "$tmp/f1"'

# Local edit at the top, a removed lesson; the release edits the bottom.
{ echo "- local line"; cat "$role"; } > "$tmp/r" && cp "$tmp/r" "$role"
rm "$lesson" && g "$app" add -A && g "$app" commit -qm local
echo "- release line" >> "$fnd/kit/factory/roles/reviewer-code.md"
echo "- reworded" >> "$fnd/kit/factory/lessons/same-check-every-path.md"
g "$fnd" commit -qam v2
fu update "$app" --local > "$tmp/f2" 2>&1
check "update asks before changing" '! grep -q "release line" "$role"'
fu update "$app" --local --yes > "$tmp/f3" 2>&1
check "update merges both changes" 'grep -q "local line" "$role" && grep -q "release line" "$role"'
check "removed lesson stays removed" '[ ! -e "$lesson" ]'
check "update is logged" 'grep -q "\"event\":\"update\"" "$app/factory/metrics.jsonl"'
check "update starts the prompt budget from the new sizes" 'grep -q "factory/roles/reviewer-code.md" "$app/factory/prompt-budget.json"'
"$fnd/install.sh" "$app" > /dev/null 2>&1
check "reinstall does not restore a removed lesson" '[ ! -e "$lesson" ]'

# A conflict changes nothing, until it is settled.
g "$app" add -A && g "$app" commit -qm updated
edit 's/release line/my own wording/' "$role"
edit 's/release line/their wording/' "$fnd/kit/factory/roles/reviewer-code.md"
echo "- extra" >> "$fnd/kit/factory/roles/reviewer-ux.md"
g "$app" commit -qam mine && g "$fnd" commit -qam v3
fu update "$app" --local --yes > "$tmp/f4" 2>&1
check "conflict is reported" 'grep -q "CONFLICT factory/roles/reviewer-code.md" "$tmp/f4"'
check "conflict changes nothing" 'grep -q "my own wording" "$role" && ! grep -q "<<<<" "$role" && ! grep -q -- "- extra" "$app/factory/roles/reviewer-ux.md"'
fu update "$app" --local --yes --keep factory/roles/reviewer-code.md > /dev/null 2>&1
check "--keep settles it" 'grep -q "my own wording" "$role" && grep -q -- "- extra" "$app/factory/roles/reviewer-ux.md"'

# A running job blocks the update.
g "$app" add -A && g "$app" commit -qm kept
echo "- more" >> "$fnd/kit/factory/roles/reviewer-ux.md" && g "$fnd" commit -qam v4
mkdir -p "$app/factory/jobs/001-x" && echo '{"stage":"build"}' > "$app/factory/jobs/001-x/job.json"
fu update "$app" --local --yes > "$tmp/f5" 2>&1
check "running job blocks update" 'grep -q "is running" "$tmp/f5"'
rm -rf "$app/factory/jobs"

# An old install: single lessons.md with a local rule, no record.
old="$tmp/app3"
mkdir -p "$old" && git -C "$old" init -q -b main
"$fnd/install.sh" "$old" > /dev/null 2>&1
rm -rf "$old/factory/.foundry" "$old/factory/lessons"
{ echo "# Lessons"; echo; cat "$fnd/kit/factory/lessons/same-check-every-path.md"; echo "- Builds: my local rule"; } > "$old/factory/lessons.md"
g "$old" add -A && g "$old" commit -qm old
fu adopt "$old" > /dev/null 2>&1 && fu update "$old" --local --yes > "$tmp/f6" 2>&1
check "old lessons.md is split" '[ ! -e "$old/factory/lessons.md" ]'
check "local rule survives the split" 'grep -rq "my local rule" "$old/factory/lessons"'
check "shipped rule is not duplicated" '[ "$(grep -rl "Specs: when an input" "$old/factory/lessons" | wc -l | tr -d " ")" = 1 ]'

# --- projects and web -----------------------------------------------------
check "install puts a project on the list" 'grep -q "/app2\"" "$FOUNDRY_HOME/projects.json"'
fu projects --local > "$tmp/p1" 2>&1
check "projects shows changes waiting" 'grep -q "^app2 .*changes waiting" "$tmp/p1"'
fu remove "$tmp/app3" > /dev/null 2>&1
check "remove takes it off the list" '! grep -q "/app3\"" "$FOUNDRY_HOME/projects.json"'

port=$((20000 + RANDOM % 20000))
"$fnd/bin/foundry" web --port "$port" > "$tmp/web.log" 2>&1 &
web_pid=$!
url="http://127.0.0.1:$port"
for _ in $(seq 50); do curl -sf "$url/" > "$tmp/page" 2>/dev/null && break; sleep 0.2; done
token="$(sed -n 's/^const TOKEN = "\(.*\)";$/\1/p' "$tmp/page")"
code() { curl -s -o "$tmp/reply" -w '%{http_code}' "$@"; }
post() { code -H "X-Foundry-Token: $token" -d "$2" "$url$1"; }
field() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["data"][sys.argv[2]])' "$tmp/reply" "$1"; }
# Resolved, as the list stores it (macOS temp folders are symlinked).
real="$(cd "$app" && pwd -P)"
check "page served with a token" '[ -n "$token" ]'
check "api needs the token" '[ "$(code "$url/api/state?source=local")" = 403 ]'
check "api refuses another host name" '[ "$(code -H "Host: evil.example:$port" -H "X-Foundry-Token: $token" "$url/api/state")" = 403 ]'
check "state lists the project" '[ "$(code -H "X-Foundry-Token: $token" "$url/api/state?source=local")" = 200 ] && grep -q "\"app2\"" "$tmp/reply"'
post /api/preview "{\"path\":\"$tmp/nowhere\",\"source\":\"local\"}" > /dev/null
check "unlisted folder is refused" 'grep -q "on your list" "$tmp/reply"'
post /api/preview "{\"path\":\"$real\",\"source\":\"local\"}" > /dev/null
digest="$(field digest)"
check "preview shows a diff" 'grep -q "+- more" "$tmp/reply"'
post /api/apply "{\"path\":\"$real\",\"source\":\"local\",\"digest\":\"stale\"}" > /dev/null
check "apply refuses what wasn't reviewed" 'grep -q "Review it again" "$tmp/reply" && ! grep -q -- "- more" "$app/factory/roles/reviewer-ux.md"'
post /api/apply "{\"path\":\"$real\",\"source\":\"local\",\"digest\":\"$digest\"}" > /dev/null
check "apply updates the project" 'grep -q -- "- more" "$app/factory/roles/reviewer-ux.md"'
kill "$web_pid"; web_pid=""

# --- reviewers from another tool ------------------------------------------
xr="$tmp/xr"; mkdir -p "$xr/bin" "$xr/factory/jobs/001-x" && cp "$here/kit/factory/xreview.py" "$here/kit/factory/activity.py" "$xr/factory/" && mkdir -p "$xr/factory/roles" && : > "$xr/factory/roles/reviewer-code.md"
git -C "$xr" init -q -b main && echo a > "$xr/a.txt" && g "$xr" add -A && g "$xr" commit -qm base
cat > "$xr/bin/agy" <<'FAKE'
#!/bin/sh
[ "$1" = models ] && { printf 'gemini-x\tGemini X\n'; exit 0; }
case "$FAKE" in
  changes) printf 'thinking...\n\033[1mVERDICT: CHANGES\033[0m\n\n## Checks\nt: pass\n\n## Findings\n1. [new] a.txt:1 bad\n' ;;
  pass)    printf 'VERDICT: PASS\n\n## Findings\nNone.\n' ;;
  noverdict) echo "I looked and it seems fine" ;;
  edits)   echo x >> a.txt; printf 'VERDICT: PASS\n' ;;
  cache)   mkdir -p __pycache__ && echo x > __pycache__/a.pyc; printf 'VERDICT: PASS\n' ;;
  hang)    sleep 30 ;;
  args)    printf 'VERDICT: PASS\n\n## Notes\nargs: %s\n' "$*" ;;
esac
FAKE
chmod +x "$xr/bin/agy"
xrun() { (cd "$xr" && FAKE="$1" PATH="$xr/bin:$PATH" python3 factory/xreview.py review antigravity reviewer-code --worktree "$xr" --job "$xr/factory/jobs/001-x" --round 1 2>"$tmp/xerr"); }
out="$(xrun changes)"
check "other-tool review returns the verdict" '[ "$out" = CHANGES ]'
review="$xr/factory/jobs/001-x/round-1/review-code.md"
check "review file starts with the verdict" '[ "$(head -1 "$review")" = "VERDICT: CHANGES" ]'
check "review names the tool that wrote it" 'grep -q "Reviewed by: antigravity" "$review"'
check "preamble and colour codes are dropped" '! grep -q "thinking" "$review" && ! grep -q "\[1m" "$review"'
rm -rf "$xr/factory/jobs/001-x/round-1"
xrun noverdict > /dev/null; code=$?
check "no verdict fails with a reason" '[ "$code" = 2 ] && grep -q "gave no review" "$tmp/xerr" && [ ! -e "$review" ]'
xrun edits > /dev/null; code=$?
check "a reviewer that edits files is discarded" '[ "$code" = 2 ] && grep -q "changed the worktree" "$tmp/xerr" && [ ! -e "$review" ]'
git -C "$xr" checkout -q -- a.txt
(cd "$xr" && FAKE=hang FOUNDRY_XREVIEW_TIMEOUT=1 PATH="$xr/bin:$PATH" python3 factory/xreview.py review antigravity reviewer-code --worktree "$xr" --job "$xr/factory/jobs/001-x" --round 1 2>"$tmp/xerr" >/dev/null); code=$?
check "a hung reviewer times out" '[ "$code" = 2 ] && grep -q "took longer" "$tmp/xerr"'
(cd "$xr" && PATH="/usr/bin:/bin" /usr/bin/env python3 factory/xreview.py review antigravity reviewer-code --worktree "$xr" --job "$xr/factory/jobs/001-x" --round 1 2>"$tmp/xerr" >/dev/null); code=$?
check "a missing tool fails with a reason" '[ "$code" = 2 ] && grep -q "not installed" "$tmp/xerr"'
log="$xr/factory/jobs/001-x/activity.jsonl"
check "activity log records start, end and failures" '[ "$(grep -c "\"event\": \"start\"" "$log")" = 5 ] && grep -q "\"event\": \"end\", \"note\": \"CHANGES\"" "$log" && grep -q "\"event\": \"fail\"" "$log"'
python3 "$xr/factory/activity.py" "$xr/factory/jobs/001-x" builder claude-code start
check "activity.py appends a line" 'tail -1 "$log" | grep -q "\"role\": \"builder\""'
check "activity.py refuses a bad event" '! python3 "$xr/factory/activity.py" "$xr/factory/jobs/001-x" builder claude-code nope 2> /dev/null'
check "playbook explains cross-tool review and fallback" 'grep -q "Reviewers from another tool" "$here/kit/factory/playbook.md" && grep -q "review_fallbacks" "$here/kit/factory/playbook.md"'
check "config has review_tool and reviewers" 'grep -q "\"review_tool\": \"same\"" "$here/kit/factory/config.json" && grep -q "\"reviewers\"" "$here/kit/factory/config.json"'
# model choice and review panels
(cd "$xr" && FAKE=args PATH="$xr/bin:$PATH" python3 factory/xreview.py review antigravity:gemini-x reviewer-code --worktree "$xr" --job "$xr/factory/jobs/001-x" --round 2 --name antigravity >/dev/null 2>"$tmp/xerr"); code=$?
panel="$xr/factory/jobs/001-x/round-2/review-code-antigravity.md"
check "tool:model passes the model flag" '[ "$code" = 0 ] && grep -q -- "--model gemini-x" "$panel"'
check "review says which model wrote it" 'grep -q "Reviewed by: antigravity, model gemini-x" "$panel"'
check "a panel member gets its own file" '[ -e "$panel" ] && [ ! -e "$xr/factory/jobs/001-x/round-2/review-code.md" ]'
(cd "$xr" && FAKE=args PATH="$xr/bin:$PATH" python3 factory/xreview.py review antigravity reviewer-code --worktree "$xr" --job "$xr/factory/jobs/001-x" --round 3 >/dev/null 2>&1)
check "without a model no model flag is passed" '! grep -q -- "--model" "$xr/factory/jobs/001-x/round-3/review-code.md"'
printf '#!/bin/sh\necho VERDICT: PASS\n' > "$xr/bin/grok"; chmod +x "$xr/bin/grok"
(cd "$xr" && PATH="$xr/bin:$PATH" python3 factory/xreview.py review grok:fast reviewer-code --worktree "$xr" --job "$xr/factory/jobs/001-x" --round 4 >/dev/null 2>"$tmp/xerr"); code=$?
check "a model for a tool with no model flag fails loudly" '[ "$code" = 2 ] && grep -q "choose a model for" "$tmp/xerr" && [ ! -e "$xr/factory/jobs/001-x/round-4/review-code.md" ]'
check "xreview models lists a tool's models" '(cd "$xr" && PATH="$xr/bin:$PATH" python3 factory/xreview.py models antigravity) | grep -q "gemini-x"'
rm -rf "$xr/factory/jobs/001-x/round-5"
(cd "$xr" && FAKE=cache PATH="$xr/bin:$PATH" python3 factory/xreview.py review antigravity reviewer-code --worktree "$xr" --job "$xr/factory/jobs/001-x" --round 5 >/dev/null 2>&1); code=$?
check "test caches left by a reviewer are not an edit" '[ "$code" = 0 ] && [ -e "$xr/factory/jobs/001-x/round-5/review-code.md" ]'
# proven findings, principles, the enforcement ladder
good="$tmp/good.md"; bad="$tmp/bad.md"
printf 'VERDICT: CHANGES\n\n## Findings\n1. [new] a.js:3 broken\n   Run: node a.js\n   Output: TypeError\n2. [case 002] b.js:1 style\n   Evidence: b.js:1\n\n## Notes\nx\n' > "$good"
printf 'VERDICT: CHANGES\n\n## Findings\n1. [new] a.js:3 broken\n   Run: node a.js\n2. [new] c.js:9 slow\n\n## Notes\nx\n' > "$bad"
printf 'VERDICT: PASS\n\n## Findings\nNone.\n' > "$tmp/none.md"
check "findings.py passes proven findings" 'python3 "$here/kit/factory/findings.py" "$good" > /dev/null'
check "findings.py passes a review with none" 'python3 "$here/kit/factory/findings.py" "$tmp/none.md" > /dev/null'
python3 "$here/kit/factory/findings.py" "$bad" > "$tmp/fout"; code=$?
check "findings.py flags a finding with no proof" '[ "$code" = 1 ] && grep -q "2 unproven" "$tmp/fout" && grep -q "c.js:9" "$tmp/fout"'
for role in security ux ui code; do
  check "reviewer-$role asks for proof on each finding" 'grep -q "Run:" "$here/kit/factory/roles/reviewer-$role.md" && grep -q "Evidence:" "$here/kit/factory/roles/reviewer-$role.md"'
done
printf 'VERDICT: PASS\nBrowser: driven\n\n## Findings\nNone.\n' > "$tmp/b-ok.md"
printf 'VERDICT: PASS\nBrowser: unavailable\n\n## Findings\nNone.\n' > "$tmp/b-no.md"
printf 'VERDICT: PASS\n\n## Findings\nNone.\n' > "$tmp/b-miss.md"
check "findings.py --browser accepts driven" 'python3 "$here/kit/factory/findings.py" --browser "$tmp/b-ok.md" | grep -q "browser driven"'
python3 "$here/kit/factory/findings.py" --browser "$tmp/b-no.md" > "$tmp/bout1"; code1=$?
python3 "$here/kit/factory/findings.py" --browser "$tmp/b-miss.md" > "$tmp/bout2"; code2=$?
check "findings.py --browser fails on unavailable and missing" '[ "$code1" = 1 ] && [ "$code2" = 1 ] && grep -q "browser unavailable" "$tmp/bout1" && grep -q "browser missing" "$tmp/bout2"'
check "ux and ui reviews must carry a Browser line" 'grep -q "^Browser: driven" "$here/kit/factory/roles/reviewer-ux.md" && grep -q "^Browser: driven" "$here/kit/factory/roles/reviewer-ui.md" && grep -q "builder.s screenshots" "$here/kit/factory/roles/reviewer-ux.md"'
check "playbook stops the job when a reviewer has no browser" 'grep -q "findings.py --browser" "$here/kit/factory/playbook.md" && grep -q "browser_unverified" "$here/kit/factory/playbook.md"'
check "builder records its browser use" 'grep -q "^Browser: driven" "$here/kit/factory/roles/builder.md"'
printf 'VERDICT: CHANGES\n\n## Findings\n1. [new] a.js:3 broken\n   Run: `grep -n x a.js`\n   Output:\n   ```\n   3:x\n   ```\n\n## Notes\nx\n' > "$tmp/fence.md"
check "findings.py accepts Output in a block on the next lines" 'python3 "$here/kit/factory/findings.py" "$tmp/fence.md" | grep -q "0 unproven"'
(cd "$xr" && PATH="$xr/bin:$PATH" python3 factory/xreview.py review antigravity "reviewer-code 14101" --worktree "$xr" --job "$xr/factory/jobs/001-x" --round 6 >/dev/null 2>"$tmp/xerr"); code=$?
check "xreview refuses an unknown role without logging a start" '[ "$code" = 2 ] && grep -q "no role file" "$tmp/xerr" && ! grep -q "14101" "$xr/factory/jobs/001-x/activity.jsonl"'
check "playbook re-runs another tool's reviewer for proof" 'grep -q "Rewrite it, giving each of these findings proof" "$here/kit/factory/playbook.md"'
check "docs reviewer is an extra reviewer that writes review-docs.md" 'head -1 "$here/kit/factory/roles/reviewer-docs.md" | grep -qx "extension: review" && grep -q "round-<N>/review-docs.md" "$here/kit/factory/roles/reviewer-docs.md" && grep -q "^name: reviewer-docs" "$here/kit/.claude/agents/reviewer-docs.md"'
check "docs reviewer asks for proof and has its own lane" 'grep -q "Run:" "$here/kit/factory/roles/reviewer-docs.md" && grep -q "Evidence:" "$here/kit/factory/roles/reviewer-docs.md" && grep -q "Do not review code" "$here/kit/factory/roles/reviewer-docs.md"'
check "builder updates docs and code reviewer defers to docs" 'grep -q "^## Docs" "$here/kit/factory/roles/builder.md" && grep -q "reviewer-docs" "$here/kit/factory/roles/reviewer-code.md"'
check "playbook guards the context and can resume a job" 'grep -q "^## Context" "$here/kit/factory/playbook.md" && grep -q "^## /factory resume <job-id>" "$here/kit/factory/playbook.md" && grep -q "resume <job-id>" "$here/kit/.claude/skills/factory/SKILL.md"'
check "roles search before they open" '(for r in builder reviewer-security reviewer-ux reviewer-ui reviewer-code reviewer-docs; do grep -q "Search before you open" "$here/kit/factory/roles/$r.md" || exit 1; done)'
check "playbook points to its on-demand parts, which exist" 'grep -q "factory/playbook-xreview.md" "$here/kit/factory/playbook.md" && grep -q "factory/playbook-improve.md" "$here/kit/factory/playbook.md" && grep -q "^### Improve: apply" "$here/kit/factory/playbook-improve.md" && grep -q "xreview.py review" "$here/kit/factory/playbook-xreview.md"'
check "the split playbook is shorter and loses no section" '[ "$(wc -l < "$here/kit/factory/playbook.md")" -lt 600 ] && for h in "## Context" "## Question gate" "### Question gate" "### Review round N" "### Merge" "### Run ends" "## Extra roles and skills"; do grep -q "$h" "$here/kit/factory/playbook.md" || exit 1; done'
check "builder runs a premise check on a repeated finding" 'grep -q "Premise check" "$here/kit/factory/roles/builder.md" && grep -q "third guess" "$here/kit/factory/roles/builder.md" && grep -q "premise check" "$here/kit/factory/playbook.md" && grep -q "Premise check" "$here/kit/factory/roles/coach.md"'
check "approver writes ship notes and never deploys" 'grep -q "^## Ship notes" "$here/kit/factory/roles/approver.md" && grep -q "Never write a command that" "$here/kit/factory/roles/approver.md" && grep -q "Ship notes" "$here/kit/factory/playbook.md"'
check "planner writes stories and backlog lines only, and plan is a command" 'grep -q "^## /factory plan <goal>" "$here/kit/factory/playbook.md" && grep -q "You never edit code" "$here/kit/factory/roles/planner.md" && grep -q "after:" "$here/kit/factory/roles/planner.md" && grep -q "^name: planner" "$here/kit/.claude/agents/planner.md" && grep -q "plan <goal>" "$here/kit/.claude/skills/factory/SKILL.md"'
check "the factory lists its only stops and never asks to continue" 'grep -q "^## When you may stop" "$here/kit/factory/playbook.md" && grep -q "Never ask \"should I continue" "$here/kit/factory/playbook.md" && grep -q "^## Never ask to continue" "$here/kit/factory/runtimes/common.md" && grep -q "^## Never ask to continue" "$here/kit/factory/roles/builder.md" && grep -q "^## Never ask to continue" "$here/kit/factory/roles/spec-writer.md" && grep -q "run it once more" "$here/kit/factory/playbook.md"'
check "playbook sends unproven findings back" 'grep -q "findings.py" "$here/kit/factory/playbook.md"'
check "builder reproduces a finding before fixing it" 'grep -q "Not reproduced" "$here/kit/factory/roles/builder.md"'
check "principles ship, and builder and code reviewer read them" '[ "$(ls "$here/kit/factory/principles" | wc -l)" -ge 8 ] && grep -q "factory/principles" "$here/kit/factory/roles/builder.md" && grep -q "factory/principles" "$here/kit/factory/roles/reviewer-code.md"'
check "spec-writer settles questions by running something first" 'grep -q "running something settles it" "$here/kit/factory/roles/spec-writer.md"'
check "coach grades how each case is enforced" 'grep -q "enforced_by" "$here/kit/factory/roles/coach.md" && grep -q "never enforced" "$here/kit/factory/roles/coach.md" && grep -q "enforced_by" "$here/kit/factory/roles/auditor.md"'
check "playbook has /factory models and role_models" 'grep -q "## /factory models" "$here/kit/factory/playbook-xreview.md" && grep -q "\"role_models\"" "$here/kit/factory/config.json"'

# --- report.py: follow-up, trial, digest ----------------------------------
rp="$tmp/rp"; mkdir -p "$rp/factory/improvements" "$rp/factory/answer-key/cases" "$rp/factory/jobs" && git -C "$rp" init -q -b main
git -C "$rp" config user.email t@t && git -C "$rp" config user.name t
cp "$here/kit/factory/report.py" "$rp/factory/" && echo '{"base_branch":"main"}' > "$rp/factory/config.json"
echo a > "$rp/app.py"; echo b > "$rp/other.py"; git -C "$rp" add -A
GIT_AUTHOR_DATE="2020-01-01T10:00:00" GIT_COMMITTER_DATE="2020-01-01T10:00:00" git -C "$rp" commit -qm init
for j in 001-a 002-b 003-c; do
  git -C "$rp" checkout -q -b factory/$j; echo $j >> "$rp/app.py"; [ $j = 002-b ] && echo x >> "$rp/other.py"
  git -C "$rp" commit -qam "job $j"; git -C "$rp" checkout -q main
  GIT_COMMITTER_DATE="2020-01-0${j:2:1}T10:00:00" git -C "$rp" merge --no-ff -q factory/$j -m "Merge factory/$j"
done
echo h >> "$rp/other.py"; GIT_AUTHOR_DATE="2020-01-05T10:00:00" GIT_COMMITTER_DATE="2020-01-05T10:00:00" git -C "$rp" commit -qam "tweak other"
GIT_AUTHOR_DATE="2020-01-06T10:00:00" GIT_COMMITTER_DATE="2020-01-06T10:00:00" git -C "$rp" commit -q --allow-empty -m 'Revert "Merge factory/003-c"'
today="$(date +%Y-%m-%d)"
cat > "$rp/factory/metrics.jsonl" <<EOF
{"job":"000-z","date":"2019-12-01","ended":"merged","rounds":4,"reworks":1,"changes":{"code":3},"recurred":[]}
{"job":"001-a","date":"$today","ended":"merged","rounds":2,"reworks":0,"changes":{"code":1,"ux":0},"recurred":["001"]}
{"job":"002-b","date":"$today","ended":"merged","rounds":1,"reworks":0,"changes":{"code":0,"ux":1},"recurred":[]}
{"job":"003-c","date":"$today","ended":"merged","rounds":3,"reworks":1,"changes":{"code":2,"ux":0},"recurred":["001"]}
EOF
python3 "$rp/factory/report.py" followup > "$tmp/rp1"
check "followup sorts merged jobs into as-is, edited and reverted" 'grep -q "001-a: used as it was" "$tmp/rp1" && grep -q "002-b: edited by hand.*other.py" "$tmp/rp1" && grep -q "003-c: reverted" "$tmp/rp1"'
check "followup does not count another job merge as a hand edit" 'grep -q "\"job\": \"001-a\".*\"edited\": false" "$rp/factory/metrics.jsonl" && grep -q "\"job\": \"001-a\".*\"later_jobs_touched\": 2" "$rp/factory/metrics.jsonl"'
python3 "$rp/factory/report.py" followup > "$tmp/rp2"
check "followup writes each job once" '[ ! -s "$tmp/rp2" ] && [ "$(grep -c "\"event\": \"followup\"" "$rp/factory/metrics.jsonl")" = 3 ]'
printf 'status: applied\ntarget: factory/roles/builder.md\napplied_after: 000-z\n\n## Why\nSkipped the empty state.\n' > "$rp/factory/improvements/001-x.md"
printf 'status: proposed\ntarget: factory/roles/reviewer-ux.md\napplied_after:\n\n## Why\nSame focus fix twice.\n\n## Change\n### Replace\n```\nCheck focus.\n```\n### With\n```\nCheck focus and the ring colour.\n```\n' > "$rp/factory/improvements/002-y.md"
printf 'check: manual\nsource: 000-z x, finding 1\n\n## Symptom\nNever needed.\n' > "$rp/factory/answer-key/cases/001-never.md"
python3 "$rp/factory/report.py" trial > "$tmp/rp3"
check "trial shows runs so far and before and after" 'grep -q "improvement 001 .*3 of 3 runs.*ready for the coach" "$tmp/rp3" && grep -q "rounds 4.0 -> 2.0" "$tmp/rp3" && grep -q "edited or reverted after merge" "$tmp/rp3"'
python3 "$rp/factory/report.py" digest --days 30 > "$tmp/rp4"
check "digest counts jobs and what happened after merge" 'grep -q "3 finished: 3 merged" "$tmp/rp4" && grep -q "1 used as they were, 1 edited by hand, 1 reverted" "$tmp/rp4"'
check "digest lists reviewers, the repeated case, improvements" 'grep -q "code: 3 findings raised in 2 of 3 jobs" "$tmp/rp4" && grep -q "Case 001 came back in 2 runs" "$tmp/rp4" && grep -q "in trial: 001" "$tmp/rp4"'
check "digest shows a proposal as old line and new line" 'grep -q "old: Check focus." "$tmp/rp4" && grep -q "new: Check focus and the ring colour." "$tmp/rp4" && grep -q "approve 002" "$tmp/rp4"'
check "digest says so when no job finished in the period" 'python3 "$rp/factory/report.py" digest --days -1 | grep -q "No jobs finished"'
python3 "$rp/factory/report.py" archive 001 > "$tmp/rp5"
check "archive moves a case aside and never deletes it" '[ -f "$rp/factory/answer-key/archive/001-never.md" ] && [ ! -f "$rp/factory/answer-key/cases/001-never.md" ]'
check "playbook runs followup, offers /factory review, and coach and CLI know report.py" 'grep -q "report.py followup" "$here/kit/factory/playbook.md" && grep -q "^## /factory review" "$here/kit/factory/playbook-improve.md" && grep -q "report.py trial" "$here/kit/factory/playbook-improve.md" && grep -q "followup" "$here/kit/factory/roles/coach.md" && grep -q "factory/report.py" "$here/bin/foundry"'

# --- prompt budget and weight ---------------------------------------------
mkdir -p "$rp/factory/roles" "$rp/factory/lessons" "$rp/.claude/agents"
python3 - "$rp" <<'PY'
import sys
r=sys.argv[1]
open(r+"/factory/roles/builder.md","w").write("Build it. Never skip tests.\n"+"Keep each change small and say why in the commit message every time. "*10+"\nSee `factory/gone.md` and run `python3 factory/missing.py`.\nIn job 004 the builder broke the filter once.\n")
open(r+"/factory/roles/reviewer-code.md","w").write("Review the diff. Keep each change small and say why in the commit message every time.\n")
open(r+"/.claude/agents/builder.md","w").write("Read factory/roles/builder.md.\n")
open(r+"/factory/lessons/a.md","w").write("- one short lesson\n")
PY
python3 "$rp/factory/report.py" budget > "$tmp/pb0"; code0=$?
check "budget says so when none is set" '[ "$code0" = 1 ] && grep -q "No budget yet" "$tmp/pb0"'
python3 "$rp/factory/report.py" budget --set > "$tmp/pb1"
check "budget --set records every prompt file" 'grep -q "factory/roles/builder.md" "$rp/factory/prompt-budget.json" && grep -q "factory/lessons (all)" "$rp/factory/prompt-budget.json" && grep -q "budget set for" "$tmp/pb1"'
python3 "$rp/factory/report.py" prompts > "$tmp/pb2"
check "prompts lists stale references, incident residue and repeated sentences" 'grep -q "Stale references.*: 2" "$tmp/pb2" && grep -q "factory/gone.md" "$tmp/pb2" && grep -q "Incident residue.*: 1" "$tmp/pb2" && grep -q "Sentences repeated.*: [1-9]" "$tmp/pb2"'
words=$(wc -w < "$rp/factory/roles/builder.md")
printf 'status: proposed\ntarget: factory/roles/builder.md\n\n## Change\n### With\n```\n%s\n```\n' "$(python3 -c "print(' '.join(['extra']*60))")" > "$rp/factory/improvements/010-grow.md"
python3 "$rp/factory/report.py" check "$rp/factory/improvements/010-grow.md" > "$tmp/pb3"; code3=$?
check "check refuses a change that grows a file past its budget" '[ "$code3" = 1 ] && grep -q "REFUSED" "$tmp/pb3" && grep -q "shorter text" "$tmp/pb3"'
printf 'status: proposed\ntarget: factory/roles/builder.md\n\n## Change\n### Replace\n```\n%s\n```\n### With\n```\nShort rule.\n```\n' "$(python3 -c "print(' '.join(['old']*60))")" > "$rp/factory/improvements/011-trim.md"
python3 "$rp/factory/report.py" check "$rp/factory/improvements/011-trim.md" > "$tmp/pb4"; code4=$?
check "check allows a change that replaces text with less" '[ "$code4" = 0 ] && grep -q "^ok:" "$tmp/pb4"'
printf 'status: proposed\ntarget: factory/roles/builder.md\n\n## Change\n### With\n```\nOne more small rule.\n```\n' > "$rp/factory/improvements/012-small.md"
check "check allows a small addition inside the margin" 'python3 "$rp/factory/report.py" check "$rp/factory/improvements/012-small.md" | grep -q "^ok:"'
printf 'kind: new-lesson\nadds: factory/lessons/b.md\n\n## Change\n### New file: factory/lessons/b.md\n```\n%s\n```\n' "$(python3 -c "print(' '.join(['lesson']*80))")" > "$rp/factory/improvements/013-lesson.md"
python3 "$rp/factory/report.py" check "$rp/factory/improvements/013-lesson.md" > "$tmp/pb7"
check "check budgets the lessons together" 'grep -q REFUSED "$tmp/pb7"'
rm "$rp/factory/improvements/010-grow.md" "$rp/factory/improvements/011-trim.md" "$rp/factory/improvements/012-small.md" "$rp/factory/improvements/013-lesson.md"
printf 'one extra paragraph of text added to the builder role file by hand\n%.0s' 1 2 3 4 5 6 7 8 9 10 >> "$rp/factory/roles/builder.md"
python3 "$rp/factory/report.py" budget > "$tmp/pb5"
check "budget lists a file that is over its limit" 'grep -q "1 over their limit" "$tmp/pb5" && grep -q "factory/roles/builder.md" "$tmp/pb5"'
python3 "$rp/factory/report.py" digest --days 99999 | grep -A4 "Prompt weight" > "$tmp/pb6"
check "digest has a Prompt weight section naming the file over budget" 'grep -q "agent, skill and rule files hold" "$tmp/pb6" && grep -q "Over their budget: factory/roles/builder.md" "$tmp/pb6"'
python3 - "$rp" <<'PY'
import sys
p=sys.argv[1]+"/factory/roles/builder.md"
open(p,"w").write("Build it.\n")
PY
python3 "$rp/factory/report.py" budget --ratchet > /dev/null
check "ratchet lowers the budget of a file that got smaller" 'python3 -c "import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d[\"files\"][\"factory/roles/builder.md\"] <= 3 else 1)" "$rp/factory/prompt-budget.json"'
check "playbook applies the budget in Improve: apply, and update re-baselines it" 'grep -q "report.py check" "$here/kit/factory/playbook-improve.md" && grep -q "budget --ratchet" "$here/kit/factory/playbook-improve.md" && grep -q "prompt-budget.json" "$here/kit/factory/playbook.md" && grep -q "budget.*--set" "$here/bin/foundry" && grep -q "prompt-budget.json" "$here/bin/foundry" && grep -q "word budget" "$here/kit/factory/roles/coach.md"'

# --- 3.7: reads, stale proposals, trims -----------------------------------
python3 "$rp/factory/report.py" reads > "$tmp/rd1"
check "reads counts what each role is told to read" 'grep -q "^role | total" "$tmp/rd1"'
printf 'Read every file in `factory/lessons/`.\nRead every file in `factory/answer-key/cases/` whose `stage:` line is `ux` or `all`.\n' > "$rp/factory/roles/reviewer-ux.md"
printf 'stage: ux\ncheck: manual\nsource: 000-z x\n\n## Symptom\nUx one two three.\n' > "$rp/factory/answer-key/cases/002-ux.md"
printf 'stage: code\ncheck: manual\nsource: 000-z x\n\n## Symptom\nCode only.\n' > "$rp/factory/answer-key/cases/003-code.md"
printf 'Read every file in `factory/answer-key/cases/`.\n' > "$rp/factory/roles/builder.md"
python3 "$rp/factory/report.py" reads > "$tmp/rd2"
ux=$(grep "^reviewer-ux " "$tmp/rd2" | cut -d'|' -f4 | tr -d ' '); bld=$(grep "^builder " "$tmp/rd2" | cut -d'|' -f4 | tr -d ' ')
check "reads filters cases by stage for a reviewer but not for the builder" '[ "$ux" -gt 0 ] && [ "$bld" -gt "$ux" ]'
rm "$rp/factory/answer-key/cases/002-ux.md" "$rp/factory/answer-key/cases/003-code.md"
printf 'status: proposed\ntarget: factory/roles/reviewer-ux.md\n\n## Why\nOld idea.\n\n## Change\n### Replace\n```\nold text\n```\n### With\n```\nnew text\n```\n' > "$rp/factory/improvements/020-old.md"
touch -t 201901010000 "$rp/factory/improvements/020-old.md"
for n in 1 2; do printf '{"job":"04%s-q","date":"%s","ended":"merged","rounds":1,"reworks":0,"changes":{},"recurred":[]}\n' "$n" "$today" >> "$rp/factory/metrics.jsonl"; done
python3 "$rp/factory/report.py" digest --days 99999 | grep -A14 "Proposed changes" > "$tmp/st1"
check "digest marks a proposal that has waited many runs" 'grep -q "waiting [0-9]* runs: decide or reject it" "$tmp/st1"'
rm "$rp/factory/improvements/020-old.md"
printf 'status: proposed\nkind: trim\ntarget: factory/roles/reviewer-ux.md\n\n## Change\n### Replace\n```\nold text here\n```\n### With\n```\nnew\n```\n' > "$rp/factory/improvements/021-trim.md"
python3 "$rp/factory/report.py" check "$rp/factory/improvements/021-trim.md" > "$tmp/tr1"; ct1=$?
check "a trim to a reviewer is refused until the seeded test has passed" '[ "$ct1" = 1 ] && grep -q "seeded-bug test" "$tmp/tr1"'
printf 'status: proposed\nkind: trim\ntarget: factory/roles/reviewer-ux.md\ngolden: pass 4/4 2026-12-19\n\n## Change\n### Replace\n```\nold text here\n```\n### With\n```\nnew\n```\n' > "$rp/factory/improvements/021-trim.md"
check "a trim to a reviewer is allowed after golden: pass" '! python3 "$rp/factory/report.py" check "$rp/factory/improvements/021-trim.md" | grep -q REFUSED'
rm "$rp/factory/improvements/021-trim.md"
check "kit has the golden-test file and the auditor prompt review and coach scope" 'grep -q "golden: pass 4/4" "$here/kit/factory/golden-test.md" && grep -q "^## Prompt review" "$here/kit/factory/roles/auditor.md" && grep -q "kind: trim" "$here/kit/factory/roles/coach.md" && grep -q "Don.t read the playbook, roles or skills up front" "$here/kit/factory/roles/coach.md" && grep -q "kind: trim" "$here/kit/factory/playbook.md"'

# --- answer key -----------------------------------------------------------
cases="$repo/factory/answer-key/cases"
mkdir -p "$repo/src" && echo "a { color: #333 }" > "$repo/src/a.css"
printf 'stage: ui\ncheck: ! grep -rqE "#[0-9a-fA-F]{3,6}" src\n' > "$cases/001-hex.md"
printf 'stage: code\ncheck: test -d src\nenforced_by: check\n' > "$cases/002-src.md"
printf 'stage: ux\ncheck: manual\n' > "$cases/003-manual.md"
printf 'stage: code\ncheck: echo "no widget yet"; exit 3\nenforced_by: check\n' > "$cases/004-na.md"
"$repo/factory/answer-key/run.sh" "$repo" > "$tmp/out6" 2>&1
check "run.sh fails on a failing case" '[ $? -ne 0 ]'
check "run.sh reports counts" 'grep -q "2 run, 1 failed, 1 manual, 1 not applicable" "$tmp/out6"'
check "run.sh shows a not-applicable case, not a pass" 'grep -q "^N/A  004-na: no widget yet" "$tmp/out6" && ! grep -q "PASS 004-na" "$tmp/out6"'
check "coach rules explain exit 3" 'grep -q "exit code 3" "$here/kit/factory/roles/coach.md" && grep -q "never .exit 0." "$here/kit/factory/roles/coach.md"'
rm "$repo/src/a.css"
check "run.sh passes when fixed" '"$repo/factory/answer-key/run.sh" "$repo" > /dev/null'

# 3.8: scope.py, precheck, timing
sj="$tmp/scopejob"; swt="$tmp/scopewt"; mkdir -p "$sj/round-1" "$swt"
git -C "$swt" init -q -b main && git -C "$swt" config user.email t@t && git -C "$swt" config user.name t
echo a > "$swt/app.py"; echo a > "$swt/page.html"; git -C "$swt" add -A && git -C "$swt" commit -qm one
printf '{"worktree":"%s"}\n' "$swt" > "$sj/job.json"
for r in security ux ui code docs; do printf 'VERDICT: PASS\n' > "$sj/round-1/review-$r.md"; done
printf 'VERDICT: CHANGES\n' > "$sj/round-1/review-code.md"
python3 "$here/kit/factory/scope.py" reviewers "$sj" 1 > "$tmp/s1"
check "scope.py prints nothing in round 1 and saves HEAD" '[ ! -s "$tmp/s1" ] && [ -s "$sj/round-1/head.txt" ]'
echo b >> "$swt/app.py"; git -C "$swt" commit -qam two
python3 "$here/kit/factory/scope.py" reviewers "$sj" 2 > "$tmp/s2"
check "scope.py reruns CHANGES and code-area reviewers, skips ux and ui" 'grep -q "^run code" "$tmp/s2" && grep -q "^run security" "$tmp/s2" && grep -q "^run docs" "$tmp/s2" && grep -q "^skip ux" "$tmp/s2" && grep -q "^skip ui" "$tmp/s2"'
echo c >> "$swt/page.html"; git -C "$swt" commit -qam three
for r in security ux ui code docs; do printf 'VERDICT: PASS\n' > "$sj/round-2/review-$r.md"; done
python3 "$here/kit/factory/scope.py" reviewers "$sj" 3 > "$tmp/s3"
check "scope.py reruns ux and ui when a UI file changed" 'grep -q "^run ux" "$tmp/s3" && grep -q "^run ui" "$tmp/s3"'
mkdir -p "$sj/round-3"; printf 'oops\n' > "$sj/round-3/review-ux.md"; echo d >> "$swt/app.py"; git -C "$swt" commit -qam four
python3 "$here/kit/factory/scope.py" reviewers "$sj" 4 > "$tmp/s4"
check "scope.py reruns a reviewer whose last file has no verdict" 'grep -q "^run ux" "$tmp/s4"'
check "playbook has the precheck, scope and background learning" 'grep -q "^### Precheck" "$here/kit/factory/playbook.md" && grep -q "factory/scope.py reviewers" "$here/kit/factory/playbook.md" && grep -q "run_in_background" "$here/kit/factory/runtimes/claude-code.md" && grep -q "latest review of each reviewer" "$here/kit/factory/roles/approver.md"'
tj="$rp/factory/jobs/900-t"; mkdir -p "$tj"
printf '%s\n' '{"ts":"2026-12-01T10:00:00Z","role":"builder","tool":"x","event":"start","note":""}' '{"ts":"2026-12-01T10:20:00Z","role":"builder","tool":"x","event":"end","note":""}' '{"ts":"2026-12-01T10:20:00Z","role":"reviewer-code","tool":"x","event":"start","note":""}' '{"ts":"2026-12-01T10:22:00Z","role":"reviewer-code","tool":"x","event":"end","note":""}' > "$tj/activity.jsonl"
python3 "$rp/factory/report.py" timing > "$tmp/tm" 2>&1
check "report.py timing shows minutes per stage" 'grep -q "900-t" "$tmp/tm" && grep -q "20.0" "$tmp/tm" && grep -q "average" "$tmp/tm"'
rm -rf "$tj"

# Job numbers are claimed on their own, so two slugs can't share one
check "playbook claims the job number itself" 'grep -q "mkdir factory/jobs/.claim-<NNN>" "$here/kit/factory/playbook.md"'
check "playbook counts claims when it picks the job number" 'grep -q "ls -A factory/jobs" "$here/kit/factory/playbook.md"'
cj="$tmp/claimed"; mkdir -p "$cj/factory/jobs/001-x" "$cj/factory/jobs/.claim-001"; echo '{}' > "$cj/factory/jobs/001-x/job.json"
python3 -B -c 'import runpy, sys; print(*[j["id"] for j in runpy.run_path(sys.argv[1])["project_jobs"](sys.argv[2])])' "$here/bin/foundry" "$cj" > "$tmp/cj"
check "project_jobs lists the job and not its claim" '[ "$(cat "$tmp/cj")" = "001-x" ]'

# Two sessions pick the same number, then claim it at the same time. The list and
# claim commands are the playbook's own, read from its step 1.
two="$tmp/two sessions"; mkdir -p "$two/factory/jobs/003-x" "$two/factory/jobs/.claim-003"
step1="$(sed -n '/^1\. \*\*Create the job/,/^2\. /p' "$here/kit/factory/playbook.md")"
list_cmd="$(echo "$step1" | grep -o '`ls [^`]*`' | head -1 | tr -d '`')"
claim_cmd="$(echo "$step1" | grep -o '`mkdir [^`]*\.claim-<NNN>`' | head -1 | tr -d '`')"
pick_number() { (cd "$two" && last="$(eval "$list_cmd" | sed -nE 's/^(\.claim-)?([0-9]{3}).*/\2/p' | sort -n | tail -1)" && printf '%03d\n' $((10#${last:-0} + 1))); }
# claim_job <number> <slug>: claim it or one of the next four, make the job folder, print the number.
claim_job() (
  cd "$two" || exit 1
  for i in 0 1 2 3 4; do
    n="$(printf '%03d' $((10#$1 + i)))"
    if eval "${claim_cmd//<NNN>/$n}" 2>/dev/null; then mkdir "factory/jobs/$n-$2" && echo "$n"; exit; fi
  done
  exit 1
)
pick_a="$(pick_number)"; pick_b="$(pick_number)"
claim_job "$pick_a" fix-login > "$tmp/na" & a=$!
claim_job "$pick_b" dark-mode > "$tmp/nb" & b=$!
wait "$a" "$b"
na="$(cat "$tmp/na")"; nb="$(cat "$tmp/nb")"
check "two sessions that pick the same number get different ones" '[ "$pick_a $pick_b" = "004 004" ] && { [ "$na $nb" = "004 005" ] || [ "$na $nb" = "005 004" ]; } && [ -d "$two/factory/jobs/$na-fix-login" ] && [ -d "$two/factory/jobs/$nb-dark-mode" ]'

# port.py: a free port for each role, inside the job's block
pj="$tmp/ports app/factory/jobs/003-x"; mkdir -p "$pj"
# P starts two free blocks: one for this job, and one more for the second session's job below
P="$(python3 - <<'PY'
import socket
def free(port):
    for family, host in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
        try:
            with socket.socket(family) as s:
                s.settimeout(1)
                if s.connect_ex((host, port)) == 0:
                    return False
        except OSError:
            pass
    return True
print(next(p for p in range(21000, 30000, 10) if all(free(p + i) for i in range(20))))
PY
)"
echo "{\"port_base\": $((P - 30))}" > "$pj/../../config.json"
port()  { python3 "$here/kit/factory/port.py" "$pj" "$@" 2> "$tmp/perr"; }
ports() { python3 -c 'import json, sys; got = json.load(open(sys.argv[1])); sys.exit(got != json.loads(sys.argv[2]))' "$pj/ports.json" "$1"; }
# hold <host> <port>...: listen on them until drop. Fails when the host can't be used.
hold() {
  rm -f "$tmp/held"
  python3 - "$tmp/held" "$@" <<'PY' &
import pathlib, socket, sys, time
socks = []
try:
    for port in sys.argv[3:]:
        s = socket.socket(socket.AF_INET6 if ":" in sys.argv[2] else socket.AF_INET)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((sys.argv[2], int(port)))
        s.listen(50)
        socks.append(s)
except OSError as why:
    sys.exit(f"hold: {why}")
pathlib.Path(sys.argv[1]).touch()
time.sleep(300)
PY
  hold_pid=$!
  for _ in $(seq 100); do [ -e "$tmp/held" ] && return 0; kill -0 "$hold_pid" 2>/dev/null || break; sleep 0.1; done
  hold_pid=""; return 1
}
drop() { kill "$hold_pid"; wait "$hold_pid" 2>/dev/null; hold_pid=""; }

out="$(port builder "$P")"; code=$?
check "port.py gives a free port and records it" '[ "$code" = 0 ] && [ "$out" = "$P" ] && ports "{\"builder\": $P}"'
hold 127.0.0.1 $((P + 1)); out="$(port reviewer-ux $((P + 1)))"; drop
check "port.py skips a held port and keeps other entries" '[ "$out" = $((P + 2)) ] && ports "{\"builder\": $P, \"reviewer-ux\": $((P + 2))}"'
out="$(port reviewer-ui $((P + 2)))"
check "port.py never reuses another role's port" '[ "$out" = $((P + 3)) ]'
if hold ::1 $((P + 5)); then
  out="$(port reviewer-six $((P + 5)))"; drop
  check "port.py sees a listener on ::1 only" '[ "$out" = $((P + 6)) ]'
else
  echo "skip port.py on ::1: no IPv6 here"
fi
rm "$pj/ports.json"
hold 127.0.0.1 $((P + 9)); out="$(port builder $((P + 9)))"; drop
check "port.py wraps inside the job's block" '[ "$out" = "$P" ]'
rm "$pj/ports.json"
hold 127.0.0.1 $(seq "$P" $((P + 9))); out="$(port builder "$P")"; code=$?; drop
check "port.py fails when the whole block is held" '[ "$code" = 1 ] && [ -z "$out" ] && grep -q "$P to $((P + 9))" "$tmp/perr" && ports "{}"'
rm "$pj/ports.json"
hold 127.0.0.1 $((P + 1)) $((P + 2))
port reviewer-ux $((P + 1)) > "$tmp/p1" & p1=$!
port reviewer-ui $((P + 2)) > "$tmp/p2" & p2=$!
wait "$p1" "$p2"; drop
ux="$(cat "$tmp/p1")"; ui="$(cat "$tmp/p2")"
check "port.py gives two roles at once different ports" '[ "$ux" -gt $((P + 2)) ] && [ "$ui" -gt $((P + 2)) ] && [ "$ux" != "$ui" ] && ports "{\"reviewer-ux\": $ux, \"reviewer-ui\": $ui}"'
rm "$pj/ports.json"; mkdir "$pj/ports.json"
out="$(port builder "$P")"; code=$?
check "port.py still answers when it can't record" '[ "$code" = 0 ] && [ "$out" = "$P" ] && grep -q "not recorded" "$tmp/perr"'
rmdir "$pj/ports.json"
for junk in ' ' '{"builder": 47' '\xff\xfe' '[]' 'null' '{"a": [1]}' "{\"a\": \"$P\"}"; do
  printf "$junk" > "$pj/ports.json"
  out="$(port builder "$P")"; code=$?
  check "port.py ignores and replaces a corrupt ports.json: '$junk'" '[ "$code" = 0 ] && [ "$out" = "$P" ] && [ "$(wc -l < "$tmp/perr")" -eq 1 ] && grep -q "^port:.*corrupt ports\.json" "$tmp/perr" && ports "{\"builder\": $P}"'
  out="$(port reviewer-ux "$P")"
  check "port.py reads the replaced ports.json as usual: '$junk'" '[ "$out" = $((P + 1)) ] && [ ! -s "$tmp/perr" ] && ports "{\"builder\": $P, \"reviewer-ux\": $((P + 1))}"'
done
: > "$pj/ports.json"
out="$(port builder "$P")"; code=$?
check "port.py takes an empty ports.json as no ports, silently" '[ "$code" = 0 ] && [ "$out" = "$P" ] && [ ! -s "$tmp/perr" ]'
printf '{"builder": 47' > "$pj/ports.json"; chmod 444 "$pj/ports.json"
if [ ! -w "$pj/ports.json" ]; then
  out="$(port builder "$P")"; code=$?
  check "port.py answers when a corrupt ports.json is read-only" '[ "$code" = 0 ] && [ "$out" = "$P" ] && grep -q "not recorded" "$tmp/perr" && grep -q "^port:.*corrupt ports\.json" "$tmp/perr" && ! grep -q Traceback "$tmp/perr" && [ "$(cat "$pj/ports.json")" = "{\"builder\": 47" ]'
else
  echo "skip port.py on a read-only ports.json: running as root"
fi
rm -f "$pj/ports.json"
out="$(port builder $((P + 10)))"; code=$?
check "port.py refuses a port outside the block" '[ "$code" != 0 ] && [ -z "$out" ] && [ -s "$tmp/perr" ]'
mkdir "$pj/../x"; out="$(python3 "$here/kit/factory/port.py" "$pj/../x" builder "$P" 2> "$tmp/perr")"; code=$?
check "port.py refuses a job folder without a number" '[ "$code" != 0 ] && [ -z "$out" ] && [ -s "$tmp/perr" ]'
# The two sessions' jobs above: 004 owns the block at P, 005 the next one
echo "{\"port_base\": $((P - 40))}" > "$two/factory/config.json"
j4="$(echo "$two"/factory/jobs/004-*)"; j5="$(echo "$two"/factory/jobs/005-*)"
hold 127.0.0.1 $((P + 10)); out4="$(pj="$j4" port builder "$P")"; out5="$(pj="$j5" port builder $((P + 10)))"; drop
check "port.py skips the second session's held port and leaves the first's alone" '[ "$out4" = "$P" ] && [ "$out5" = $((P + 11)) ] && pj="$j4" ports "{\"builder\": $P}" && pj="$j5" ports "{\"builder\": $((P + 11))}"'
check "port.py is wired into the playbook, xreview and the sensitive list" '(for f in kit/factory/playbook.md kit/factory/xreview.py bin/foundry; do grep -q "factory/port\.py" "$here/$f" || exit 1; done)'
(cd "$xr" && FAKE=args PATH="$xr/bin:$PATH" python3 factory/xreview.py review antigravity reviewer-code --worktree "$xr" --job "$xr/factory/jobs/001-x" --round 7 --port 5131 >/dev/null 2>&1)
check "xreview tells a reviewer with a port to run port.py" 'grep -q "factory/port.py\" \"/.*/factory/jobs/001-x\" reviewer-code 5131 " "$xr/factory/jobs/001-x/round-7/review-code.md"'
check "xreview without a port says nothing about port.py" '! grep -q "port.py" "$xr/factory/jobs/001-x/round-3/review-code.md"'

# --- project-local skills (this repo only; not installed from kit) --------
for name in design-principles project-goals empirical-research; do
  check "project-local skill $name exists in both folders" '[ -f "$here/.agents/skills/$name/SKILL.md" ] && [ -f "$here/.claude/skills/$name/SKILL.md" ]'
  check "project-local skill $name is identical in both folders" 'cmp -s "$here/.agents/skills/$name/SKILL.md" "$here/.claude/skills/$name/SKILL.md"'
  check "project-local skill $name is not in kit" '[ ! -e "$here/kit/.agents/skills/$name" ] && [ ! -e "$here/kit/.claude/skills/$name" ]'
  check "OpenCode command $name reads the skill" 'grep -q ".claude/skills/$name/SKILL.md" "$here/.opencode/commands/$name.md"'
done
check "fresh install does not copy project-local skills" '[ ! -e "$repo/.agents/skills/design-principles" ] && [ ! -e "$repo/.claude/skills/project-goals" ]'
check "AGENTS.md points at the three project-local skills" 'grep -q "/design-principles" "$here/AGENTS.md" && grep -q "/project-goals" "$here/AGENTS.md" && grep -q "/empirical-research" "$here/AGENTS.md"'

echo
[ "$fails" -eq 0 ] && echo "all passed" || echo "$fails failed"
[ "$fails" -eq 0 ]
