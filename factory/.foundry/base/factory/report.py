#!/usr/bin/env python3
"""Facts the factory learns from, worked out from git and metrics.jsonl. No model runs.

    python3 factory/report.py followup [--days N]   what happened to merged jobs afterwards
    python3 factory/report.py trial                 improvements still being judged
    python3 factory/report.py digest [--days N]     the weekly review (default 7 days)
    python3 factory/report.py archive <case id>     move an unused answer-key case aside
    python3 factory/report.py prompts [--all]       size, growth, duplication and stale references of every agent and skill file
    python3 factory/report.py budget [--set|--ratchet]   show, set or lower the word budget of each prompt file
    python3 factory/report.py timing [N]            minutes per stage of the last N jobs (default 10), from activity.jsonl
    python3 factory/report.py reads                 how many words each role is told to read per run
    python3 factory/report.py check <improvement>   refuse a change that grows a file past its budget,
                                                    or trims a reviewer that has not passed the seeded test

`followup` looks, N days after each merge (config `followup_days`, default 7), at
what people did on the base branch to the files the job changed: no commit means
the job was used as it was; a commit by someone other than the factory means it
was edited; a `Revert` commit naming the merge means it was undone. It appends one
`{"event":"followup"}` line per job to factory/metrics.jsonl. It never edits code.
"""
import datetime
import glob
import json
import math
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FACTORY = ROOT / "factory"
TRIAL_RUNS = 3          # runs the coach waits for before judging an improvement
STALE_RUNS = 10         # a manual answer-key case unused for this many runs is a candidate to archive
MAX_PROPOSALS = 3
STALE_PROPOSAL_RUNS = 5   # a proposal still open after this many runs is flagged for a decision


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

def age_runs(imp, rs):
    """Finished runs since the improvement file was first committed (or last modified)."""
    rel_path = str(imp["path"].relative_to(ROOT))
    stamp = git("log", "--diff-filter=A", "--format=%cI", "--", rel_path).strip().splitlines()
    when = stamp[-1][:10] if stamp else datetime.date.fromtimestamp(imp["path"].stat().st_mtime).isoformat()
    return sum(1 for r in rs if r.get("date", "") > when)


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
        waited = age_runs(imp, rs)
        late = f", waiting {waited} runs: decide or reject it" if waited >= STALE_PROPOSAL_RUNS else ""
        print(f"- {imp['id']} ({imp['status']}, {imp['target']}{late}): {why}")
        if imp["status"] == "proposed":
            print(f"    old: {old or '(adds to the end)'}\n    new: {new}")
        print(f"    /factory improve approve {imp['id']}   or   reject {imp['id']}" if imp["status"] == "proposed"
              else f"    /factory improve revert {imp['id']}   or   reject {imp['id']}")
    if len(waiting) > MAX_PROPOSALS:
        print(f"- {len(waiting) - MAX_PROPOSALS} more waiting; they come up next review.")
    if not waiting:
        print("Nothing needs to change. Stop here.")
    print()
    print("## Prompt weight")
    for line in prompt_summary(days):
        print(line)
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


# --- prompts: weight of the agents and skills, and the budget on it ------------------

BUDGET_FILE = FACTORY / "prompt-budget.json"
MARGIN = 10                      # percent a file may grow over its baseline before an addition must cut
PROMPT_GLOBS = ("factory/roles/*.md", "factory/playbook*.md", "factory/runtimes/*.md",
                "factory/principles/*.md", "factory/assess.md", "factory/skills/*.md",
                ".claude/skills/*/SKILL.md", ".agents/skills/*/SKILL.md",
                ".claude/agents/*.md", ".opencode/commands/*.md")
LESSONS = "factory/lessons (all)"          # the lessons folder and lessons-repo.md count as one budget
RUNTIME_PATHS = ("factory/jobs", "factory/stories", "factory/answer-key/archive",
                 "factory/assessment", "factory/lessons.md", "factory/worktrees")
HEADER_FILES = 4                 # a sentence in this many files is a deliberate header, not duplication
MIN_WORDS = 9


def prompt_files():
    found = []
    for pattern in PROMPT_GLOBS:
        found += sorted(glob.glob(str(ROOT / pattern)))
    return [Path(f) for f in found]


def rel(path):
    return str(Path(path).relative_to(ROOT))


def count(text):
    return len(text.split())


def lessons_words():
    total = 0
    for f in sorted((FACTORY / "lessons").glob("*.md")) + [FACTORY / "lessons-repo.md"]:
        if f.exists():
            total += count(f.read_text())
    return total


def sizes():
    out = {rel(f): count(f.read_text()) for f in prompt_files()}
    out[LESSONS] = lessons_words()
    return out


def load_budget():
    try:
        return json.loads(BUDGET_FILE.read_text())
    except (OSError, ValueError):
        return None


def limit(baseline, budget):
    return math.ceil(baseline * (1 + budget.get("margin_percent", MARGIN) / 100))


def save_budget(files):
    BUDGET_FILE.write_text(json.dumps({"margin_percent": MARGIN, "files": dict(sorted(files.items()))}, indent=1) + "\n")


def words_at(path, days):
    before = (datetime.datetime.now() - datetime.timedelta(days=days)).isoformat()
    sha = git("log", "-1", f"--before={before}", "--format=%H").strip()
    if not sha:
        return None
    if path == LESSONS:
        names = [n for n in git("ls-tree", "-r", "--name-only", sha, "factory/").split()
                 if n.startswith("factory/lessons/") or n == "factory/lessons-repo.md"]
        return sum(count(git("show", f"{sha}:./{n}")) for n in names)
    out = subprocess.run(["git", "-C", str(ROOT), "show", f"{sha}:./{path}"], capture_output=True, text=True)
    return count(out.stdout) if out.returncode == 0 else None


def block_words(text, name):
    m = re.search(rf"### {name}[^\n]*\n```[^\n]*\n(.*?)```", text, re.S)
    return count(m.group(1)) if m else 0


def improvement_growth():
    """Words added to each file by improvements that are applied (With minus Replace)."""
    out = {}
    for imp in improvements():
        if imp["status"] != "applied":
            continue
        key = imp["target"] if imp["target"] and not imp["target"].startswith("factory/lessons/") else LESSONS
        grew = block_words(imp["text"], "With") - block_words(imp["text"], "Replace")
        out[key] = out.get(key, 0) + max(grew, 0)
    return out


def sentences(text):
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    for part in re.split(r"(?<=[.!?])\s+|\n", text):
        part = re.sub(r"\s+", " ", part).strip(" -*`>#|")
        if len(part.split()) >= MIN_WORDS:
            yield part


def duplicates():
    where = {}
    for f in prompt_files():
        for sent in set(sentences(f.read_text())):
            where.setdefault(sent, set()).add(rel(f))
    out = {}
    for sent, files in where.items():
        if 1 < len(files) < HEADER_FILES:
            for f in files:
                out.setdefault(f, []).append((sent, sorted(files - {f})))
    return out


def dangling():
    out = {}
    for f in prompt_files():
        for ref in sorted(set(re.findall(r"`(?:python3 )?((?:factory|\.claude|\.agents)/[A-Za-z0-9_.\-/]+)", f.read_text()))):
            ref = ref.rstrip("/.")
            if "<" in ref or any(ref == r or ref.startswith(r + "/") for r in RUNTIME_PATHS):
                continue
            if not (ROOT / ref).exists():
                out.setdefault(rel(f), []).append(ref)
    return out


INCIDENT = re.compile(r"\b(?:job|case)\s+\d{3}\b|\b\d{3}-[a-z][a-z0-9]+(?:-[a-z0-9]+)+")


def residue():
    out = {}
    for f in prompt_files():
        text = re.sub(r"`[^`\n]*`", " ", re.sub(r"```.*?```", " ", f.read_text(), flags=re.S))
        hits = [line.strip() for line in text.splitlines() if INCIDENT.search(line)]
        if hits:
            out[rel(f)] = hits
    return out


def density(text):
    return 100.0 * len(re.findall(r"\b(?:never|always|must|do not|don't)\b", text, re.I)) / max(count(text), 1)


def cmd_budget(args):
    now = sizes()
    if "--set" in args:
        save_budget(now)
        print(f"budget set for {len(now)} files, {sum(now.values())} words in all; margin {MARGIN}%")
        return 0
    budget = load_budget()
    if budget is None:
        print("No budget yet. Run: python3 factory/report.py budget --set")
        return 1
    files = dict(budget["files"])
    if "--ratchet" in args:
        lowered = 0
        for name, words in now.items():
            if name not in files or words < files[name]:
                lowered += name in files
                files[name] = words
        save_budget(files)
        print(f"budget lowered for {lowered} files")
        return 0
    over = [(n, now[n], limit(b, budget)) for n, b in files.items() if n in now and now[n] > limit(b, budget)]
    print(f"{len(files)} files budgeted; {len(over)} over their limit")
    for name, words, lim in over:
        print(f"- {name}: {words} words, limit {lim}")
    return 0


def cmd_check(args):
    path = Path(args[0]) if args else None
    if not path or not path.exists():
        print("check: give the improvement file")
        return 2
    budget = load_budget()
    if budget is None:
        print("check: no budget yet, so nothing to refuse (python3 factory/report.py budget --set)")
        return 0
    text = path.read_text()
    target = field(text, "target")
    if field(text, "kind") == "trim" and target.startswith("factory/roles/reviewer-") \
            and not field(text, "golden").startswith("pass"):
        print(f"REFUSED: {target} is a reviewer. Run the seeded-bug test (factory/golden-test.md) on the trimmed "
              f"file, then add the line `golden: pass 4/4 <date>` to the improvement.")
        return 1
    if not target:
        adds = field(text, "adds")
        if adds.startswith("factory/lessons/"):
            target = LESSONS
        else:
            print("check: a new agent or skill file is not gated; it is counted in the weight report")
            return 0
    base = budget["files"].get(target)
    if base is None:
        print(f"check: {target} has no budget, so nothing to refuse")
        return 0
    if target == LESSONS:
        added = sum(count(b) for b in re.findall(r"### New file:[^\n]*\n```[^\n]*\n(.*?)```", text, re.S))
        delta = added
    else:
        delta = block_words(text, "With") - block_words(text, "Replace")
    now = sizes().get(target, 0)
    if delta > 0 and now + delta > limit(base, budget):
        print(f"REFUSED: {target} is {now} words and its limit is {limit(base, budget)}; this change adds {delta}. "
              f"Replace existing text with shorter text so the file does not grow past its limit.")
        return 1
    print(f"ok: {target} {now} -> {now + delta} words (limit {limit(base, budget)})")
    return 0


STAGE_OF = {"spec-writer": "spec", "planner": "spec", "approver": "approve", "reviewer-code": "code", "reviewer-ux": "ux",
            "reviewer-ui": "ui", "reviewer-security": "security", "reviewer-docs": "docs"}


def case_words(stage):
    total = 0
    for c in cases():
        st = field(c["text"], "stage")
        if stage is None or st in (stage, "all", ""):
            total += count(c["text"])
    return total


def role_reads():
    """Words each role is told to read before it works: its own file, the
    lessons, the principles and answer-key cases it names, and anything else its file says to read."""
    sz = sizes()
    rows = []
    for f in sorted((FACTORY / "roles").glob("*.md")):
        text = f.read_text()
        name = f.stem
        own = count(text)
        lessons = lessons_words() if "factory/lessons" in text else 0
        principles = sum(w for n, w in sz.items() if n.startswith("factory/principles/")) if "factory/principles" in text else 0
        cases_w = 0
        if "answer-key/cases" in text:
            cases_w = case_words(STAGE_OF.get(name) if "whose `stage:`" in text else None)
        other = 0
        if "`factory/roles/*.md`" in text:
            other += sum(w for n, w in sz.items() if n.startswith("factory/roles/"))
        if "`factory/playbook.md`" in text and name != "planner":
            other += sz.get("factory/playbook.md", 0)
        if "`factory/skills/*.md`" in text:
            other += sum(w for n, w in sz.items() if n.startswith("factory/skills/"))
        if "factory/improvements" in text:
            other += sum(count(i["text"]) for i in improvements())
        rows.append({"role": name, "own": own, "lessons": lessons, "principles": principles,
                     "cases": cases_w, "other": other,
                     "total": own + lessons + principles + cases_w + other})
    return sorted(rows, key=lambda r: -r["total"])


def cmd_reads(_args):
    rows = role_reads()
    print("# Words each role is told to read per run (its file, lessons, principles, cases, other)\n")
    print("role | total | own file | cases | lessons | principles | other")
    for r in rows:
        print(f"{r['role']} | {r['total']} | {r['own']} | {r['cases']} | {r['lessons']} | {r['principles']} | {r['other']}")
    return 0


def prompt_rows(days=7):
    now = sizes()
    budget = load_budget()
    grown = improvement_growth()
    dups, dang, res = duplicates(), dangling(), residue()
    rows = []
    for name, words in now.items():
        base = budget["files"].get(name) if budget else None
        before = words_at(name, days)
        text = "" if name == LESSONS else (ROOT / name).read_text()
        rows.append({"file": name, "words": words, "baseline": base,
                     "limit": limit(base, budget) if base is not None else None,
                     "over": base is not None and words > limit(base, budget),
                     "growth": None if before is None else words - before,
                     "from_improvements": grown.get(name, 0),
                     "duplicates": dups.get(name, []), "dangling": dang.get(name, []),
                     "residue": res.get(name, []), "density": density(text) if text else 0.0})
    return sorted(rows, key=lambda r: -r["words"])


def cmd_prompts(args):
    rows = prompt_rows()
    total, base = sum(r["words"] for r in rows), sum(r["baseline"] or 0 for r in rows)
    print(f"# Prompt weight: {len(rows)} files, {total} words" + (f" (baseline {base})" if base else " (no budget set)"))
    print("\nfile | words | limit | 7-day growth | from improvements | rules per 100 words")
    shown = rows if "--all" in args else rows[:12]
    for r in shown:
        grow = "?" if r["growth"] is None else f"{r['growth']:+d}"
        print(f"{r['file']} | {r['words']}{' OVER' if r['over'] else ''} | {r['limit'] or '-'} | {grow} | "
              f"+{r['from_improvements']} | {r['density']:.1f}")
    if len(rows) > len(shown):
        print(f"({len(rows) - len(shown)} smaller files not shown; --all lists them)")
    for title, key in (("Stale references (a path or command that does not exist)", "dangling"),
                       ("Incident residue (a rule naming one job or case, which belongs in a case or a check)", "residue"),
                       ("Sentences repeated in a few files (not the standard headers)", "duplicates")):
        items = [r for r in rows if r[key]]
        print(f"\n## {title}: {sum(len(r[key]) for r in items)}")
        for r in items[:6]:
            first = r[key][0]
            shown_text = first[0] if key == "duplicates" else first
            extra = f" (also in {', '.join(first[1])})" if key == "duplicates" else ""
            print(f"- {r['file']}: {len(r[key])}, e.g. {str(shown_text)[:110]}{extra}")
    print()
    cmd_reads([])
    return 0


def prompt_summary(days):
    rows = prompt_rows(days)
    total = sum(r["words"] for r in rows)
    known = [r["growth"] for r in rows if r["growth"] is not None]
    over = [r for r in rows if r["over"]]
    lines = [f"{len(rows)} agent, skill and rule files hold {total} words"
             + (f"; {sum(known):+d} in the last {days} days." if known else ".")]
    if over:
        lines.append("Over their budget: " + ", ".join(f"{r['file']} ({r['words']} > {r['limit']})" for r in over) + ".")
    grew = sorted((r for r in rows if r["growth"]), key=lambda r: -r["growth"])[:3]
    if grew and grew[0]["growth"] > 0:
        lines.append("Grew most: " + ", ".join(f"{r['file']} {r['growth']:+d}" for r in grew if r["growth"] > 0) + ".")
    heavy = [r for r in role_reads() if r["total"]][:3]
    if heavy:
        lines.append("Heaviest to run (words read before working): "
                     + ", ".join(f"{r['role']} {r['total']}" for r in heavy) + ".")
    stale = sum(len(r["dangling"]) for r in rows)
    resid = sum(len(r["residue"]) for r in rows)
    if stale or resid:
        lines.append(f"{stale} stale references and {resid} lines naming one job or case. "
                     f"`python3 factory/report.py prompts` lists them.")
    return lines


def _stage_of(role):
    if role.startswith("reviewer"):
        return "review"
    return {"spec-writer": "spec", "builder": "build", "approver": "approve", "coach": "coach",
            "auditor": "audit", "planner": "plan"}.get(role, role)


def job_timing(job):
    """Seconds per stage for one job, from its activity.jsonl. Reviewers that overlap count once."""
    path = job / "activity.jsonl"
    if not path.exists():
        return None
    open_at, spans, first, last = {}, [], None, None
    for raw in path.read_text().splitlines():
        try:
            e = json.loads(raw)
            t = datetime.datetime.strptime(e["ts"], "%Y-%m-%dT%H:%M:%SZ")
        except (ValueError, KeyError):
            continue
        key = (e["role"], e.get("tool", ""))
        if e["event"] == "start":
            open_at[key] = t
            first = first or t
        elif e["event"] in ("end", "fail") and key in open_at:
            spans.append((_stage_of(e["role"]), open_at.pop(key), t))
            last = t
    if not spans:
        return None
    out = {}
    for stage in sorted({s[0] for s in spans}):
        total, cur_end = 0.0, None
        for _, a, b in sorted(x for x in spans if x[0] == stage):
            if cur_end is None or a >= cur_end:
                total += (b - a).total_seconds()
                cur_end = b
            elif b > cur_end:
                total += (b - cur_end).total_seconds()
                cur_end = b
        out[stage] = total
    out["wall"] = (last - first).total_seconds()
    return out


def cmd_timing(args):
    count = int(args[0]) if args and args[0].isdigit() else 10
    jobs = sorted(p for p in (FACTORY / "jobs").glob("*") if p.is_dir())
    rows = [(p.name, job_timing(p)) for p in jobs]
    rows = [r for r in rows if r[1]][-count:]
    if not rows:
        print("No activity logs yet: no job has an activity.jsonl.")
        return 0
    stages = ["spec", "build", "review", "approve", "coach", "wall"]
    print("minutes   " + "  ".join(f"{s:>7}" for s in stages))
    for name, t in rows:
        print("  ".join([f"{name[:30]:<30}"] + [f"{t.get(s, 0) / 60:7.1f}" for s in stages]))
    print("  ".join([f"{'average':<30}"] + [f"{sum(r[1].get(s, 0) for r in rows) / len(rows) / 60:7.1f}" for s in stages]))
    return 0


def opt(args, name):
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else None


def main(argv):
    cmds = {"followup": cmd_followup, "trial": cmd_trial, "digest": cmd_digest, "archive": cmd_archive,
            "prompts": cmd_prompts, "reads": cmd_reads, "budget": cmd_budget, "check": cmd_check,
            "timing": cmd_timing}
    if len(argv) < 2 or argv[1] not in cmds:
        sys.exit(__doc__)
    sys.exit(cmds[argv[1]](argv[2:]))


if __name__ == "__main__":
    main(sys.argv)
