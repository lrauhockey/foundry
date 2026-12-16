#!/usr/bin/env python3
"""Check that every finding in a review file carries proof.

    python3 factory/findings.py <review.md> [...]
    python3 factory/findings.py --browser <review-ux.md> [...]

A finding is a numbered item under `## Findings`. It is proven when it has an
`Evidence:` line (a path:line, for a spec gap or a convention break), or both a
`Run:` line (the command or steps) and an `Output:` line (what they showed).
Either may have its text on the next lines, such as a fenced block.
Prints one line per unproven finding and exits 1 if there is any; exits 0 when
every finding is proven or there are none. With `--browser` it instead reads
the `Browser:` line each file must carry and prints `<path>: browser <value>`
(`driven`, `not needed`, `unavailable` or `missing`); it exits 1 for
`unavailable` or `missing`. It only reads the file: it never
runs the commands a review names, because they come from reviewed code.

Standard library only.
"""
import re
import sys

ITEM = re.compile(r"^\s*\d+\.\s")
LINE = re.compile(r"^\s*(Run|Output|Evidence):\s*(\S?)", re.I)


def findings(text):
    """The numbered findings under '## Findings', each as a list of lines."""
    items, current, inside = [], None, False
    for line in text.splitlines():
        if line.startswith("## "):
            inside = line.strip().lower() == "## findings"
            current = None
            continue
        if not inside:
            continue
        if ITEM.match(line):
            current = [line]
            items.append(current)
        elif current is not None:
            current.append(line)
    return items


def unproven(text):
    bad = []
    for item in findings(text):
        have = set()
        for i, line in enumerate(item):
            m = LINE.match(line)
            # `Output:` may be followed by a fenced or indented block on the next lines.
            if m and (m.group(2) or any(x.strip() for x in item[i + 1:i + 3])):
                have.add(m.group(1).lower())
        if not ("evidence" in have or {"run", "output"} <= have):
            bad.append(item[0].strip())
    return bad


BROWSER = re.compile(r"^\s*Browser:\s*(driven|not needed|unavailable)\s*$", re.I | re.M)


def browser(paths):
    status = 0
    for path in paths:
        with open(path) as f:
            m = BROWSER.search(f.read())
        value = m.group(1).lower() if m else "missing"
        print(f"{path}: browser {value}")
        if value in ("unavailable", "missing"):
            status = 1
    return status


def main(paths):
    status = 0
    for path in paths:
        with open(path) as f:
            text = f.read()
        total = len(findings(text))
        bad = unproven(text)
        print(f"{path}: {total} finding(s), {len(bad)} unproven")
        for line in bad:
            print(f"  unproven: {line[:120]}")
            status = 1
    return status


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--browser":
        sys.exit(browser(sys.argv[2:]))
    sys.exit(main(sys.argv[1:]))
