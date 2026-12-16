#!/usr/bin/env bash
# Run every answer-key case that has a runnable `check:` command.
# Usage: run.sh <worktree>   (default: the current directory)
# Each check runs from the worktree root; exit code 0 means PASS and exit code 3
# means NOT APPLICABLE (the code it guards isn't on this branch yet). It is
# counted and shown, never as a pass. Any other exit code is a FAIL.
# Exits 1 if any check fails.
set -u

cases_dir="$(cd "$(dirname "$0")" && pwd)/cases"
worktree="$(cd "${1:-.}" && pwd)" || { echo "no such worktree: ${1:-}" >&2; exit 2; }

fail=0 ran=0 manual=0 na=0
for case in "$cases_dir"/*.md; do
  [ -e "$case" ] || continue
  id="$(basename "$case" .md)"
  check="$(sed -n 's/^check:[[:space:]]*//p' "$case" | head -n 1)"
  if [ -z "$check" ] || [ "$check" = "manual" ]; then
    manual=$((manual + 1))
    continue
  fi
  output="$(cd "$worktree" && sh -c "$check" 2>&1)"; code=$?
  if [ "$code" -eq 3 ]; then
    na=$((na + 1))
    echo "N/A  $id${output:+: $(printf '%s' "$output" | head -n 1)}"
    continue
  fi
  ran=$((ran + 1))
  if [ "$code" -eq 0 ]; then
    echo "PASS $id"
  else
    echo "FAIL $id: $check"
    [ -n "$output" ] && printf '%s\n' "$output" | head -n 20 | sed 's/^/    /'
    fail=$((fail + 1))
  fi
done

echo "answer key: $ran run, $fail failed, $manual manual, $na not applicable"
[ "$fail" -eq 0 ]
