#!/usr/bin/env python3
"""Run one reviewer in a different coding tool than the one that built the job.

    python3 factory/xreview.py review <tool> <role> --worktree W --job J --round N --base B
                               [--port P] [--extra "text"]
    python3 factory/xreview.py tools [--probe]

`review` starts <tool> in one-shot mode inside the job's worktree, gives it the
reviewer's role file, and saves what it prints as `<job>/round-N/review-<role>.md`.
It exits 0 when that file exists with a verdict on its first line. On any
failure it exits 2 with the reason on stderr and writes no review file, so the
orchestrator can fall back to a reviewer in its own tool and tell the user.

A reviewer must not change the code. Each tool is started with its own
read-only settings where it has them, and afterwards this script checks that
the worktree's HEAD and file status are unchanged; a review from a tool that
changed anything is thrown away.

Standard library only. Every command line below is from the tool's own
documentation; the ones marked "untried" have not been run by the factory.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import activity  # noqa: E402

TIMEOUT = int(os.environ.get("FOUNDRY_XREVIEW_TIMEOUT", "900"))
VERDICT = re.compile(r"^VERDICT: (PASS|CHANGES)\s*$", re.M)
ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")

# runtime id -> (program, how it is told to stay read-only). `repo` is the main
# checkout, where the job folder and the factory's lessons live.
def command(tool, prompt, worktree, repo, seconds):
    if tool == "claude-code":
        return ["claude", "-p", prompt, "--add-dir", repo,
                "--allowedTools", "Read,Grep,Glob,Bash",
                "--disallowedTools", "Edit,Write,NotebookEdit"]
    if tool == "antigravity":
        # Plan mode refuses file writes; commands need an allow rule in headless mode.
        return ["agy", "-p", prompt, "--mode", "plan", "--add-dir", repo,
                "--settings", '{"permissions":{"allow":["command(*)"]}}',
                "--print-timeout", f"{seconds}s"]
    if tool == "codex":  # untried
        return ["codex", "exec", "-C", worktree, "-s", "workspace-write", "--skip-git-repo-check", prompt]
    if tool == "grok":  # untried
        return ["grok", "--no-auto-update", "-p", prompt]
    if tool == "copilot":  # untried
        return ["copilot", "-p", prompt, "--add-dir", repo, "--allow-tool=shell", "--allow-tool=read"]
    if tool == "opencode":  # untried
        return ["opencode", "run", prompt]
    raise Failed(f"don't know how to start '{tool}' as a reviewer")


PROGRAMS = {"claude-code": "claude", "antigravity": "agy", "codex": "codex",
            "grok": "grok", "copilot": "copilot", "opencode": "opencode"}


class Failed(Exception):
    pass


def git(worktree, *args):
    out = subprocess.run(["git", "-C", worktree, *args], capture_output=True, text=True)
    return out.stdout


def snapshot(worktree):
    return git(worktree, "rev-parse", "HEAD"), git(worktree, "status", "--porcelain")


def prompt_for(args):
    repo = str(Path(args.job).resolve().parents[2])
    port = f" Port: {args.port}." if args.port else ""
    return (
        f"You are the {args.role} reviewer for one factory job, started from a different coding tool than "
        f"the one that built it. Read {repo}/factory/roles/{args.role}.md in full and follow it exactly, "
        "with these changes: do NOT write, edit or delete any file, anywhere. Print the complete review, "
        "exactly as the role says the file should read, as your final answer, with the VERDICT line first "
        "and nothing before it. "
        f"Job folder: {args.job}/. Worktree: {args.worktree}. Branch: {args.branch}. Base: {args.base}. "
        f"Review round {args.round}.{port}{(' ' + args.extra) if args.extra else ''}")


def review(args):
    tool, role, job = args.tool, args.role, Path(args.job)
    program = PROGRAMS.get(tool)
    if not program:
        raise Failed(f"unknown tool '{tool}'")
    if not shutil.which(program):
        raise Failed(f"'{program}' is not installed or not on PATH")
    args.branch = args.branch or git(args.worktree, "rev-parse", "--abbrev-ref", "HEAD").strip()
    repo = str(job.resolve().parents[2])
    before = snapshot(args.worktree)
    argv = command(tool, prompt_for(args), args.worktree, repo, TIMEOUT)
    try:
        done = subprocess.run(argv, cwd=args.worktree, capture_output=True, text=True,
                              timeout=TIMEOUT + 5, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        raise Failed(f"{program} took longer than {TIMEOUT} seconds")
    if snapshot(args.worktree) != before:
        raise Failed(f"{program} changed the worktree, so its review was discarded")
    text = ANSI.sub("", done.stdout)
    found = VERDICT.search(text)
    if not found:
        why = (done.stderr.strip() or text.strip() or "no output").splitlines()
        raise Failed(f"{program} gave no review (exit {done.returncode}): {why[0][:300] if why else 'no output'}")
    body = text[found.start():].rstrip() + "\n"
    first, _, rest = body.partition("\n")
    body = f"{first}\n\nReviewed by: {tool} (not the tool that built this job)\n{rest}"
    out = job / f"round-{args.round}" / f"review-{role.removeprefix('reviewer-')}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body)
    return found.group(1)


def main(argv):
    top = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = top.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("review")
    r.add_argument("tool")
    r.add_argument("role", help="reviewer-code, reviewer-security, ...")
    r.add_argument("--worktree", required=True)
    r.add_argument("--job", required=True, help="the job folder, factory/jobs/<id>")
    r.add_argument("--round", required=True, type=int)
    r.add_argument("--base", default="main")
    r.add_argument("--branch", default="")
    r.add_argument("--port", default="")
    r.add_argument("--extra", default="")
    t = sub.add_parser("tools")
    t.add_argument("--probe", action="store_true", help="also ask each tool to answer OK")
    args = top.parse_args(argv)

    if args.cmd == "tools":
        for tool, program in PROGRAMS.items():
            path = shutil.which(program)
            line = f"{tool:12} {path or 'not installed'}"
            if path and args.probe:
                try:
                    out = subprocess.run(command(tool, "Reply with the single word OK.", ".", ".", 120),
                                         capture_output=True, text=True, timeout=180, stdin=subprocess.DEVNULL)
                    line += "  answers" if "OK" in out.stdout else f"  no answer: {(out.stderr or out.stdout).strip()[:80]}"
                except (subprocess.TimeoutExpired, Failed) as why:
                    line += f"  failed: {why}"
            print(line)
        return 0

    job = Path(args.job)
    short = args.role
    activity.log(job, short, args.tool, "start", f"round {args.round}, from another tool")
    try:
        verdict = review(args)
    except Failed as why:
        activity.log(job, short, args.tool, "fail", str(why))
        print(f"xreview: {why}", file=sys.stderr)
        return 2
    activity.log(job, short, args.tool, "end", verdict)
    print(verdict)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
