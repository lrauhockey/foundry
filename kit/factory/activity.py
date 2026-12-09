#!/usr/bin/env python3
"""Append one line to a job's activity log, so the web page can show who is doing what.

    python3 factory/activity.py <job folder> <role> <tool> start|end|fail|fallback [note…]

The log is `<job folder>/activity.jsonl`: one JSON object per line with
`ts, role, tool, event, note`. It is runtime state (factory/jobs/ is ignored by git).
"""
import datetime
import json
import sys
from pathlib import Path

EVENTS = ("start", "end", "fail", "fallback")


def log(job, role, tool, event, note=""):
    line = {"ts": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "role": role, "tool": tool, "event": event, "note": note}
    path = Path(job) / "activity.jsonl"
    with path.open("a") as out:
        out.write(json.dumps(line) + "\n")


def main(argv):
    if len(argv) < 5 or argv[4] not in EVENTS:
        sys.exit(__doc__)
    job = Path(argv[1])
    if not job.is_dir():
        sys.exit(f"activity: no such job folder: {job}")
    log(job, argv[2], argv[3], argv[4], " ".join(argv[5:]))


if __name__ == "__main__":
    main(sys.argv)
