#!/usr/bin/env bash
# Tests for install.sh, sync-back.sh and answer-key/run.sh. Run: tests/test-scripts.sh
set -uo pipefail

here="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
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
check "claude skill installed" '[ -f "$repo/.claude/skills/factory/SKILL.md" ]'
check "antigravity skill installed" '[ -f "$repo/.agents/skills/factory/SKILL.md" ]'
check "assess skills and procedure installed" '[ -f "$repo/.claude/skills/assess/SKILL.md" ] && [ -f "$repo/.agents/skills/assess/SKILL.md" ] && [ -f "$repo/factory/assess.md" ]'
check "9 claude agents" '[ "$(ls "$repo/.claude/agents" | wc -l | tr -d " ")" = 9 ]'
check "9 roles" '[ "$(ls "$repo/factory/roles" | wc -l | tr -d " ")" = 9 ]'
check "run.sh executable" '[ -x "$repo/factory/answer-key/run.sh" ]'
check "jobs gitignored" 'grep -qxF "/factory/jobs/" "$repo/.gitignore"'
check "AGENTS.md stub written" '[ -f "$repo/AGENTS.md" ]'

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

"$here/install.sh" "$repo" --update > "$tmp/out5" 2>&1
check "--update restores role" '! grep -q "kit rule" "$repo/factory/roles/reviewer-ui.md"'
check "--update keeps repo lessons" 'grep -q "repo rule" "$repo/factory/lessons-repo.md"'

# --- answer key -----------------------------------------------------------
cases="$repo/factory/answer-key/cases"
mkdir -p "$repo/src" && echo "a { color: #333 }" > "$repo/src/a.css"
printf 'stage: ui\ncheck: ! grep -rqE "#[0-9a-fA-F]{3,6}" src\n' > "$cases/001-hex.md"
printf 'stage: code\ncheck: test -d src\n' > "$cases/002-src.md"
printf 'stage: ux\ncheck: manual\n' > "$cases/003-manual.md"
"$repo/factory/answer-key/run.sh" "$repo" > "$tmp/out6" 2>&1
check "run.sh fails on a failing case" '[ $? -ne 0 ]'
check "run.sh reports counts" 'grep -q "2 run, 1 failed, 1 manual" "$tmp/out6"'
rm "$repo/src/a.css"
check "run.sh passes when fixed" '"$repo/factory/answer-key/run.sh" "$repo" > /dev/null'

echo
[ "$fails" -eq 0 ] && echo "all passed" || echo "$fails failed"
[ "$fails" -eq 0 ]
