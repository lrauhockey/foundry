#!/usr/bin/env python3
"""Facts the factory learns from, worked out from git and metrics.jsonl. No model runs.

    python3 factory/report.py followup [--days N]   what happened to merged jobs afterwards
    python3 factory/report.py trial                 improvements still being judged
    python3 factory/report.py digest [--days N]     the weekly review (default 7 days)
    python3 factory/report.py archive <case id>     move an unused answer-key case aside

`followup` looks, N days after each merge (config `followup_days`, default 7), at
what people did on the base branch to the files the job changed: no commit means
the job was used as it was; a commit by someone other than the factory means it
was edited; a `Revert` commit naming the merge means it was undone. It appends one
`{"event":"followup"}` line per job to factory/metrics.jsonl. It never edits code.
"""
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FACTORY = ROOT / "factory"
TRIAL_RUNS = 3          # runs the coach waits for before judging an improvement
STALE_RUNS = 10         # a manual answer-key case unused for this many runs is a candidate to archive
MAX_PROPOSALS = 3


def git(*args):
    done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
    return done.stdout if done.returncode == 0 else ""


def config():
    try:
        return json.loads((FACTORY / "config.json").read_text())
    except (OSError, ValueError):
        return {}


def metrics():
    out = []
    path = FACTORY / "metrics.jsonl"
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def runs(lines):
    return [m for m in lines if "event" not in m]


def field(text, name):
    m = re.search(rf"^{name}:[ \t]*(.*)$", text, re.M)
    return m.group(1).strip() if m else ""


def section(text, title):
    m = re.search(rf"^## {re.escape(title)}\s*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else ""


def first_line(text):
    for line in text.splitlines():
        if line.strip():
            return line.strip()
    return ""


def improvements():
    out = []
    for path in sorted((FACTORY / "improvements").glob("*.md")):
        text = path.read_text()
        out.append({"id": path.stem.split("-")[0], "path": path, "text": text,
                    "status": field(text, "status"), "after": field(text, "applied_after"),
                    "target": field(text, "target") or field(text, "adds"),
                    "result": section(text, "Result")})
    return out


def cases():
    out = []
    for path in sorted((FACTORY / "answer-key" / "cases").glob("*.md")):
        text = path.read_text()
        out.append({"id": path.stem.split("-")[0], "path": path, "text": text,
                    "check": field(text, "check"), "source": field(text, "source"),
                    "symptom": first_line(section(text, "Symptom"))})
    return out


# --- follow-up: what happened to a merged job afterwards -----------------------------

def merge_commit(job):
    out = git("log", "--merges", "--first-parent", "--format=%H", f"--grep=^Merge factory/{job}$")
    shas = out.split()
    return shas[-1] if shas else ""


def follow_up(job, sha, days):
    """Facts about the base branch in the `days` after the merge. Empty when the window is still open."""
    merged = datetime.datetime.fromisoformat(git("log", "-1", "--format=%cI", sha).strip())
    now = datetime.datetime.now(merged.tzinfo)
    if now - merged < datetime.timedelta(days=days):
        return None
    files = set(git("diff", "--name-only", f"{sha}^1", sha).split())
    until = (merged + datetime.timedelta(days=days)).isoformat()
    edits, later_jobs, reverted = [], 0, False
    log = git("log", "--first-parent", "--format=%H%x09%s", f"--until={until}", f"{sha}..HEAD")
    for row in log.splitlines():
        csha, _, subject = row.partition("\t")
        if subject.startswith("Revert") and (f"factory/{job}" in subject or sha[:7] in subject):
            reverted = True
            continue
        if subject.startswith("Merge factory/") or subject.startswith("factory:"):
            if subject.startswith("Merge factory/") and files & set(git("diff", "--name-only", f"{csha}^1", csha).split()):
                later_jobs += 1
            continue
        touched = files & set(git("show", "--name-only", "--format=", csha).split())
        if touched:
            edits.append((csha[:9], sorted(touched)))
    return {"event": "followup", "job": job, "date": now.strftime("%Y-%m-%d"), "days": days,
            "edited": bool(edits), "edit_commits": len(edits),
            "edited_files": sorted({f for _, fs in edits for f in fs})[:10],
            "reverted": reverted, "later_jobs_touched": later_jobs}


def cmd_followup(args):
    days = int(opt(args, "--days") or config().get("followup_days", 7))
    lines = metrics()
    done = {m["job"] for m in lines if m.get("event") == "followup"}
    added = []
    for run in runs(lines):
        job = run["job"]
        if job in done:
            continue
        sha = merge_commit(job)
        if not sha:
            continue
        found = follow_up(job, sha, days)
        if found:
            added.append(found)
            done.add(job)
    if added:
        with (FACTORY / "metrics.jsonl").open("a") as out:
            for found in added:
                out.write(json.dumps(found) + "\n")
    for f in added:
        what = "reverted" if f["reverted"] else ("edited by hand" if f["edited"] else "used as it was")
        print(f"followup {f['job']}: {what} after {f['days']} days"
              + (f" ({', '.join(f['edited_files'][:3])})" if f["edited"] else ""))
    return 0


# --- trial: improvements still being judged ------------------------------------------

def avg(items, key):
    vals = [float(i.get(key, 0) or 0) for i in items]
    return sum(vals) / len(vals) if vals else 0.0


def edited_share(job_ids, follow):
    seen = [follow[j] for j in job_ids if j in follow]
    return (sum(1 for f in seen if f["edited"] or f["reverted"]), len(seen))


def cmd_trial(_args):
    lines = metrics()
    rs = runs(lines)
    follow = {m["job"]: m for m in lines if m.get("event") == "followup"}
    shown = 0
    for imp in improvements():
        if imp["status"] != "applied" or imp["result"]:
            continue
        ids = [r["job"] for r in rs]
        idx = ids.index(imp["after"]) if imp["after"] in ids else len(rs) - 1
        before, after = rs[max(0, idx - TRIAL_RUNS + 1):idx + 1], rs[idx + 1:]
        print(f"improvement {imp['id']} ({imp['target']}): {len(after)} of {TRIAL_RUNS} runs since it was applied"
              + ("; ready for the coach to judge" if len(after) >= TRIAL_RUNS else ""))
        if after:
            print(f"  rounds {avg(before, 'rounds'):.1f} -> {avg(after, 'rounds'):.1f}, "
                  f"reworks {avg(before, 'reworks'):.1f} -> {avg(after, 'reworks'):.1f}, "
                  f"escalated {sum(bool(r.get('escalated')) for r in before)} -> {sum(bool(r.get('escalated')) for r in after)}, "
                  f"cases recurred {sum(len(r.get('recurred', [])) for r in before)} -> {sum(len(r.get('recurred', [])) for r in after)}")
            b, a = edited_share([r["job"] for r in before], follow), edited_share([r["job"] for r in after], follow)
            if a[1] or b[1]:
                print(f"  edited or reverted after merge {b[0]} of {b[1]} -> {a[0]} of {a[1]} (jobs followed up)")
        shown += 1
    if not shown:
        print("No improvement is being judged.")
    return 0


# --- digest: the weekly review -------------------------------------------------------

def diff_lines(imp):
    text = imp["text"]
    blocks = re.findall(r"### (Replace|With|New file:[^\n]*)\n```[^\n]*\n(.*?)```", text, re.S)
    old = next((first_line(b) for n, b in blocks if n == "Replace"), "")
    new = next((first_line(b) for n, b in blocks if n == "With" or n.startswith("New file")), "")
    return old, new


def reviews_text():
    return "\n".join(p.read_text(errors="ignore") for p in (FACTORY / "jobs").glob("*/round-*/review-*.md"))


def cmd_digest(args):
    days = int(opt(args, "--days") or 7)
    since = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
    lines = metrics()
    rs = runs(lines)
    follow = {m["job"]: m for m in lines if m.get("event") == "followup"}
    week = [r for r in rs if r.get("date", "") >= since]
    print(f"# Foundry review: the last {days} days (since {since})\n")
    if not week:
        print("No jobs finished in this period. Nothing to review.")
        return 0
    merged = [r for r in week if r.get("ended") == "merged"]
    print("## Jobs")
    print(f"{len(week)} finished: {len(merged)} merged, "
          f"{sum(r.get('ended') != 'merged' for r in week)} waiting for a human or stopped, "
          f"{sum(bool(r.get('escalated')) for r in week)} escalated, "
          f"{sum(1 for r in week if r.get('reworks'))} reworked by you. "
          f"Average rounds {avg(week, 'rounds'):.1f}.\n")
    seen = [(r["job"], follow[r["job"]]) for r in merged if r["job"] in follow]
    print("## What happened after merge")
    if seen:
        edited = [j for j, f in seen if f["edited"] and not f["reverted"]]
        reverted = [j for j, f in seen if f["reverted"]]
        print(f"{len(seen)} merged jobs followed up: {len(seen) - len(edited) - len(reverted)} used as they were, "
              f"{len(edited)} edited by hand, {len(reverted)} reverted.")
        for j, f in seen:
            if f["edited"] or f["reverted"]:
                print(f"- {j}: {'reverted' if f['reverted'] else 'edited'} ({', '.join(f['edited_files'][:3]) or 'revert commit'})")
    else:
        print("No merged job is old enough to follow up yet.")
    print()
    print("## Reviewers")
    roles = sorted({k for r in week for k in r.get("changes", {})})
    for role in roles:
        total = sum(r.get("changes", {}).get(role, 0) for r in week)
        jobs = sum(1 for r in week if r.get("changes", {}).get(role, 0))
        print(f"- {role}: {total} findings raised in {jobs} of {len(week)} jobs")
    print()
    print("## Repeated most")
    count = {}
    for r in week:
        for c in r.get("recurred", []):
            count[c] = count.get(c, 0) + 1
    by_id = {c["id"]: c for c in cases()}
    if count:
        cid, n = max(count.items(), key=lambda kv: kv[1])
        print(f"Case {cid} came back in {n} runs: {by_id.get(cid, {}).get('symptom', '(case not found)')}")
    else:
        print("No answer-key case came back this period.")
    print()
    print("## Improvements")
    imps = improvements()
    for label, pick in (("kept", lambda i: i["status"] == "applied" and i["result"].startswith("keep")),
                        ("reverted", lambda i: i["status"] == "reverted" or i["result"].startswith("revert")),
                        ("in trial", lambda i: i["status"] == "applied" and not i["result"])):
        ids = [i["id"] for i in imps if pick(i)]
        print(f"- {label}: {', '.join(ids) if ids else 'none'}")
    print()
    print("## Proposed changes (at most 3)")
    waiting = [i for i in imps if i["status"] in ("proposed", "revert-proposed")]
    for imp in waiting[:MAX_PROPOSALS]:
        why = first_line(section(imp["text"], "Why"))
        old, new = diff_lines(imp)
        print(f"- {imp['id']} ({imp['status']}, {imp['target']}): {why}")
        if imp["status"] == "proposed":
            print(f"    old: {old or '(adds to the end)'}\n    new: {new}")
        print(f"    /factory improve approve {imp['id']}   or   reject {imp['id']}" if imp["status"] == "proposed"
              else f"    /factory improve revert {imp['id']}   or   reject {imp['id']}")
    if len(waiting) > MAX_PROPOSALS:
        print(f"- {len(waiting) - MAX_PROPOSALS} more waiting; they come up next review.")
    if not waiting:
        print("Nothing needs to change. Stop here.")
    print()
    stale = stale_cases(rs)
    print("## Answer-key cases nobody has needed")
    if stale:
        for c, n in stale:
            print(f"- {c['id']}: {c['symptom']} ({n} runs, never raised or recurred). "
                  f"`/factory review archive {c['id']}` moves it aside; it is not deleted.")
    else:
        print("None.")
    return 0


def stale_cases(rs):
    """Manual cases (read by reviewers every round) with no hit in STALE_RUNS runs since they were written."""
    ids = [r["job"] for r in rs]
    tagged = reviews_text()
    recurred = {c for r in rs for c in r.get("recurred", [])}
    out = []
    for c in cases():
        if c["check"] != "manual" or c["id"] in recurred or re.search(rf"\[case {c['id']}\]", tagged):
            continue
        job = c["source"].split(" ")[0]
        if job not in ids:
            continue
        since = len(ids) - ids.index(job) - 1
        if since >= STALE_RUNS:
            out.append((c, since))
    return out


def cmd_archive(args):
    cid = args[0] if args else ""
    match = [c for c in cases() if c["id"] == cid or c["path"].stem == cid]
    if not match:
        print(f"archive: no answer-key case {cid!r}")
        return 1
    src = match[0]["path"]
    dest = FACTORY / "answer-key" / "archive" / src.name
    dest.parent.mkdir(exist_ok=True)
    moved = subprocess.run(["git", "-C", str(ROOT), "mv", str(src), str(dest)], capture_output=True)
    if moved.returncode:
        src.rename(dest)
    print(f"archived {src.relative_to(ROOT)} -> {dest.relative_to(ROOT)}")
    return 0


def opt(args, name):
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else None


def main(argv):
    cmds = {"followup": cmd_followup, "trial": cmd_trial, "digest": cmd_digest, "archive": cmd_archive}
    if len(argv) < 2 or argv[1] not in cmds:
        sys.exit(__doc__)
    sys.exit(cmds[argv[1]](argv[2:]))


if __name__ == "__main__":
    main(sys.argv)
