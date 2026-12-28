#!/usr/bin/env python3
"""Find a free port for a role's dev server, in the block of ports its job owns.

    python3 factory/port.py <job folder> <role> <port>

Prints <port> if nothing holds it, or the next free port in the job's block,
wrapping from its end to its start. Job n owns the ten ports from
`port_base + 10n` (`port_base` is in config.json, default 5100). The choice is
recorded in `<job folder>/ports.json`, one entry per role, and a port recorded
for another role is never given out. A corrupt ports.json is ignored and
rewritten. If no port is free it exits 1.
"""
import fcntl
import json
import re
import socket
import sys
from pathlib import Path


def held(port):
    for host in ("127.0.0.1", "::1"):
        try:
            socket.create_connection((host, port), timeout=1).close()
            return True
        except socket.timeout:  # not TimeoutError on Python 3.9
            return True
        except OSError:
            pass
    return False


def block_start(job):
    """The first port of the job's block, or None when its name has no number."""
    number = re.match(r"\d+", job.name)
    if not number:
        return None
    config = job.parents[1] / "config.json"
    settings = json.loads(config.read_text()) if config.is_file() else {}
    return settings.get("port_base", 5100) + 10 * int(number.group())


def load(record):
    """Lock the open ports.json until it is closed, and read it. Corrupt means no ports."""
    fcntl.flock(record, fcntl.LOCK_EX)
    record.seek(0)
    try:
        ports = json.loads(record.read() or "{}")
    except (ValueError, RecursionError):  # not UTF-8, not JSON, or nested too deep
        ports = None
    if isinstance(ports, dict) and all(type(port) is int for port in ports.values()):
        return ports
    print("port: ignoring a corrupt ports.json", file=sys.stderr)
    return {}


def pick(ports, role, asked, start):
    taken = {port for other, port in ports.items() if other != role}
    for step in range(10):
        port = start + (asked - start + step) % 10
        if port not in taken and not held(port):
            return port
    return None


def choose(job, role, asked, start):
    path = job / "ports.json"
    try:
        record = path.open("a+")
    except OSError as why:
        print(f"port: not recorded in ports.json: {why}", file=sys.stderr)
        try:
            with path.open() as record:
                ports = load(record)
        except OSError:
            ports = {}
        return pick(ports, role, asked, start)
    with record:
        ports = load(record)
        port = pick(ports, role, asked, start)
        if port:
            ports[role] = port
        record.seek(0)
        record.truncate()
        record.write(json.dumps(ports) + "\n")
    return port


def main(argv):
    if len(argv) != 4 or not argv[3].isdigit():
        sys.exit(__doc__)
    job, role, asked = Path(argv[1]).resolve(), argv[2], int(argv[3])
    if not job.is_dir():
        sys.exit(f"port: no such job folder: {job}")
    start = block_start(job)
    if start is None:
        sys.exit(f"port: the job folder's name must start with its number: {job.name}")
    if not start <= asked < start + 10:
        sys.exit(f"port: {asked} is outside this job's ports, {start} to {start + 9}")
    port = choose(job, role, asked, start)
    if port is None:
        sys.exit(f"port: no free port for {role} in {start} to {start + 9}")
    print(port)


if __name__ == "__main__":
    main(sys.argv)
