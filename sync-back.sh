#!/usr/bin/env bash
# Bring a repo's improvements to kit-owned files back into this template.
#
#   ./sync-back.sh <repo>             show each changed file's diff and ask
#   ./sync-back.sh <repo> --dry-run   only list what differs
#   ./sync-back.sh <repo> --yes       copy every changed file without asking
#
# Repo state (repo-state.txt) never comes back. For each file it also lists
# the improvements that targeted it and their scope, so you can skip changes
# marked `scope: repo`.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
kit="$here/kit"
repo="${1:-}"
mode="${2:-ask}"
if [ -z "$repo" ] || [ ! -d "$repo/factory" ]; then
  echo "usage: $0 <repo-with-factory> [--dry-run|--yes]" >&2
  exit 2
fi
repo="$(cd "$repo" && pwd)"

is_repo_state() {
  grep -qxF "$1" <(grep -v '^#' "$here/repo-state.txt" | sed '/^$/d')
}

touched_by() {
  local rel="$1" f
  for f in "$repo"/factory/improvements/*.md; do
    [ -e "$f" ] || continue
    if grep -qxF "target: $rel" "$f" && grep -qx 'status: applied' "$f"; then
      printf '%s (%s) ' "$(basename "$f" .md)" "$(sed -n 's/^scope:[[:space:]]*//p' "$f" | head -n 1)"
    fi
  done
}

base_of() {
  local rel="${1/#.claude\//_claude/}"
  rel="${rel/#.agents\//_agents/}"
  echo "$repo/factory/.foundry/base/${rel/#.opencode\//_opencode/}"
}

# Does the file match any version the template has had?
is_old_version() {
  local oid
  oid="$(git hash-object "$2")"
  git -C "$here" log --format= --raw --no-abbrev -- "kit/$1" 2>/dev/null |
    awk -v id="$oid" '$3 == id || $4 == id { found = 1 } END { exit !found }'
}

changed=0 copied=0
while IFS= read -r -d '' src; do
  rel="${src#"$kit"/}"
  is_repo_state "$rel" && continue
  theirs="$repo/$rel"
  [ -e "$theirs" ] || continue
  cmp -s "$src" "$theirs" && continue
  changed=$((changed + 1))
  # Never bring back a file that is behind the template: that would undo
  # changes made here since the repo installed it.
  base="$(base_of "$rel")"
  if [ -f "$base" ]; then
    if cmp -s "$base" "$theirs"; then
      changed=$((changed - 1)); continue
    elif ! cmp -s "$base" "$src"; then
      echo "== $rel   changed both here and in the repo: merge it by hand"
      continue
    fi
  elif is_old_version "$rel" "$theirs"; then
    echo "== $rel   behind the template, skipped"
    continue
  fi
  by="$(touched_by "$rel")"
  echo "== $rel${by:+   ← improvements: $by}"
  [ "$mode" = "--dry-run" ] && continue
  if [ "$mode" != "--yes" ]; then
    diff -u "$src" "$theirs" | sed '1,2d' || true
    read -r -p "copy into template? [y/N] " answer < /dev/tty
    [ "$answer" = "y" ] || [ "$answer" = "Y" ] || continue
  fi
  cp -p "$theirs" "$src"
  copied=$((copied + 1))
done < <(find "$kit" -type f ! -name '.DS_Store' -print0 | sort -z)

# Lessons, agents and skills the repo's factory added, which the template lacks.
for f in "$repo"/factory/improvements/*.md; do
  [ -e "$f" ] || continue
  grep -qx 'status: applied' "$f" && grep -qx 'scope: kit' "$f" || continue
  while IFS= read -r rel; do
    [ -e "$repo/$rel" ] && [ ! -e "$kit/$rel" ] || continue
    changed=$((changed + 1))
    echo "== $rel (new)   ← improvements: $(basename "$f" .md) (kit)"
    [ "$mode" = "--dry-run" ] && continue
    if [ "$mode" != "--yes" ]; then
      cat "$repo/$rel"
      read -r -p "copy into template? [y/N] " answer < /dev/tty
      [ "$answer" = "y" ] || [ "$answer" = "Y" ] || continue
    fi
    mkdir -p "$(dirname "$kit/$rel")"
    cp -p "$repo/$rel" "$kit/$rel"
    copied=$((copied + 1))
  done < <(sed -n -E 's#^adds:[[:space:]]*((factory/(lessons|roles|skills)|\.claude/agents)/[A-Za-z0-9_-]+\.md)[[:space:]]*$#\1#p' "$f")
done

echo "$changed changed, $copied copied into the template"
[ "$copied" -gt 0 ] && echo "next: review and commit in $here, then bin/foundry update <other-repo> --local"
exit 0
