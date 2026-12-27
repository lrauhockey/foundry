#!/usr/bin/env python3
"""Decide which reviewers a review round needs to run again. Reads git and files only.

    python3 factory/scope.py reviewers <job folder> <round>

Prints one line per reviewer that reviewed the previous round:
    run <name>
    skip <name>: <why>
Round 1 has no earlier round: it prints nothing and the playbook runs everyone.
A reviewer runs again when its last verdict was not PASS, or when a file changed
since the last round falls in what it looks at. Names it does not know always run.
It also saves the worktree HEAD in `round-<N>/head.txt` for the next round.
"""
import json
import subprocess
import sys
from pathlib import Path

DOC_EXT = (".md", ".rst", ".txt")
UI_EXT = (".html", ".htm", ".css", ".scss", ".sass", ".less", ".js", ".jsx", ".ts", ".tsx",
          ".vue", ".svelte", ".j2", ".jinja", ".hbs", ".erb", ".svg")
UI_DIRS = {"templates", "static", "public", "assets", "frontend", "components", "views"}


def is_doc(path):
    p = Path(path)
    return p.suffix.lower() in DOC_EXT or (p.parts and p.parts[0] in ("docs", "doc"))


def is_ui(path):
    p = Path(path)
    return p.suffix.lower() in UI_EXT or bool(UI_DIRS & set(p.parts[:-1]))


def looks_at(name, files):
    """True, False, or None when the reviewer is not one we know."""
    base = name.split("@")[0]
    if base in ("ux", "ui"):
        return any(is_ui(f) for f in files)
    if base in ("security", "code"):
        return any(not is_doc(f) for f in files)
    if base == "docs":
        return bool(files)
    return None


def git(worktree, *args):
    out = subprocess.run(["git", "-C", worktree, *args], capture_output=True, text=True)
    return out.stdout.strip() if out.returncode == 0 else None


def decide(job, rnd):
    worktree = json.loads((job / "job.json").read_text())["worktree"]
    head = git(worktree, "rev-parse", "HEAD")
    this = job / f"round-{rnd}"
    this.mkdir(exist_ok=True)
    if head:
        (this / "head.txt").write_text(head + "\n")
    prev = job / f"round-{rnd - 1}"
    prev_head = (prev / "head.txt").read_text().strip() if (prev / "head.txt").exists() else None
    files = None
    if head and prev_head:
        out = git(worktree, "diff", "--name-only", prev_head, head)
        files = out.splitlines() if out is not None else None
    lines = []
    for review in sorted(prev.glob("review-*.md")):
        name = review.stem[len("review-"):]
        first = review.read_text().splitlines()[:1]
        if not first or first[0].strip() != "VERDICT: PASS":
            lines.append(f"run {name}")
        elif files is None:
            lines.append(f"run {name}")
        elif looks_at(name, files) is None:
            lines.append(f"run {name}")
        elif looks_at(name, files):
            lines.append(f"run {name}")
        else:
            lines.append(f"skip {name}: PASS in round {rnd - 1}, no change in what it looks at")
    return lines


def main(argv):
    if len(argv) != 4 or argv[1] != "reviewers":
        sys.exit(__doc__)
    job, rnd = Path(argv[2]), int(argv[3])
    if not (job / "job.json").is_file():
        sys.exit(f"scope: no job.json in {job}")
    for line in decide(job, rnd):
        print(line)


if __name__ == "__main__":
    main(sys.argv)
