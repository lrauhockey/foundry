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

changed=0 copied=0
while IFS= read -r -d '' src; do
  rel="${src#"$kit"/}"
  is_repo_state "$rel" && continue
  theirs="$repo/$rel"
  [ -e "$theirs" ] || continue
  cmp -s "$src" "$theirs" && continue
  changed=$((changed + 1))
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

# Agents and skills the repo's factory added, which the template lacks.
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
  done < <(sed -n -E 's#^adds:[[:space:]]*((factory/(roles|skills)|\.claude/agents)/[A-Za-z0-9_-]+\.md)[[:space:]]*$#\1#p' "$f")
done

echo "$changed changed, $copied copied into the template"
[ "$copied" -gt 0 ] && echo "next: review and commit in $here, then ./install.sh <other-repo> --update"
exit 0
