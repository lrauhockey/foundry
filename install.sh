#!/usr/bin/env bash
# Install the self-improving factory into a git repo.
#
#   ./install.sh <target-repo>            copy missing files only (safe to re-run)
#   ./install.sh <target-repo> --update   merge in this checkout's version
#                                          (bin/foundry update --local); keeps
#                                          the repo's own changes
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
kit="$here/kit"
target="${1:-}"
update=false
[ "${2:-}" = "--update" ] && update=true

if [ -z "$target" ] || [ ! -d "$target" ]; then
  echo "usage: $0 <target-repo> [--update]" >&2
  exit 2
fi
target="$(cd "$target" && pwd -P)"
if ! git -C "$target" rev-parse --show-toplevel >/dev/null 2>&1; then
  echo "$target is not a git repo" >&2
  exit 1
fi
if [ "$(git -C "$target" rev-parse --show-toplevel)" != "$target" ]; then
  echo "$target is inside a git repo but is not its root" >&2
  exit 1
fi

if $update && [ -f "$target/factory/playbook.md" ]; then
  [ -f "$target/factory/.foundry/lock.json" ] || "$here/bin/foundry" adopt "$target"
  exec "$here/bin/foundry" update "$target" --local
fi
fresh=false
[ -f "$target/factory/playbook.md" ] || fresh=true

is_repo_state() {
  grep -qxF "$1" <(grep -v '^#' "$here/repo-state.txt" | sed '/^$/d')
}

added=0 kept=0
while IFS= read -r -d '' src; do
  rel="${src#"$kit"/}"
  dst="$target/$rel"
  base="${rel/#.claude\//_claude/}"
  base="${base/#.agents\//_agents/}"
  base="$target/factory/.foundry/base/${base/#.opencode\//_opencode/}"
  if [ ! -e "$dst" ]; then
    [ -e "$base" ] && continue # installed before and removed on purpose
    mkdir -p "$(dirname "$dst")"
    cp -p "$src" "$dst"
    echo "  add     $rel"
    added=$((added + 1))
  elif ! cmp -s "$src" "$dst"; then
    is_repo_state "$rel" || echo "  keep    $rel (differs from template; --update merges it)"
    kept=$((kept + 1))
  fi
done < <(find "$kit" -type f ! -name '.DS_Store' -print0 | sort -z)

chmod +x "$target/factory/answer-key/run.sh"

gitignore="$target/.gitignore"
if ! grep -qxF '/factory/jobs/' "$gitignore" 2>/dev/null; then
  [ -s "$gitignore" ] && [ -n "$(tail -c 1 "$gitignore")" ] && echo >> "$gitignore"
  echo '/factory/jobs/' >> "$gitignore"
  echo "  add     /factory/jobs/ to .gitignore"
fi

if [ ! -e "$target/AGENTS.md" ] && [ ! -e "$target/CLAUDE.md" ]; then
  cat > "$target/AGENTS.md" <<'EOF'
# AGENTS.md

Every factory role reads this file. Fill in each section; the factory has
nothing repo-specific of its own.

## Overview
What the app is and where the main code lives.

## Fresh checkout setup
Commands to run in a new worktree before anything else (install dependencies,
copy env files).

## Dev server
The command to start it on a given port, e.g. `npm run dev -- --port <port>`.

## Validation
- Tests:
- Build:
- Lint (single file):
- Type-check:

## Conventions
Style, folders, design system, anything a reviewer should hold the change to.
EOF
  echo "  add     AGENTS.md (stub: fill it in before the first job)"
elif [ ! -e "$target/AGENTS.md" ]; then
  echo "  note    no AGENTS.md: roles will read CLAUDE.md. Antigravity loads AGENTS.md"
  echo "          as rules, so consider adding one (it can just point to CLAUDE.md)."
fi

base="$(sed -n 's/.*"base_branch":[[:space:]]*"\([^"]*\)".*/\1/p' "$target/factory/config.json")"
base="${base:-main}"
if ! git -C "$target" show-ref --verify --quiet "refs/heads/$base"; then
  echo "  warning no '$base' branch: the factory branches from and merges into base_branch"
  echo "          ($base). Set base_branch in factory/config.json."
fi

if $fresh; then
  "$here/bin/foundry" adopt "$target" --fresh
fi

echo "done: $added added, $kept kept"
echo "next: commit factory/, .claude/, .agents/, .opencode/commands/ and .gitignore in $target, then run /factory <feature> (in Codex: \$factory)"
