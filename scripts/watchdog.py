#!/usr/bin/env python3
"""Night Shift watchdog: end the night at the hard stop.

    python3 scripts/watchdog.py [--pid-file PATH] [--grace 10] [--dry-run]

Reads the PID of the night's runner (written by your scheduler, e.g.
nights/<date>/run.pid) and stops it: SIGTERM to the process group, wait
`grace` seconds, then SIGKILL if it is still alive. Prints one line.

Schedule it at the window's end (cron: `0 7 * * * ...`). It is a no-op when the
PID file is missing or the process already ended.
"""
from __future__ import annotations

import argparse
import glob
import os
import signal
import sys
import time


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def stop(pid: int, grace: int, dry: bool) -> str:
    if not alive(pid):
        return "already gone (pid %d)" % pid
    if dry:
        return "would stop pid %d" % pid
    try:
        os.killpg(os.getpgid(pid), signal.SIGTERM)
    except ProcessLookupError:
        return "already gone (pid %d)" % pid
    except PermissionError:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            return "already gone (pid %d)" % pid
    deadline = time.time() + max(0, grace)
    while time.time() < deadline:
        if not alive(pid):
            return "stopped (pid %d, SIGTERM)" % pid
        time.sleep(0.25)
    try:
        os.killpg(os.getpgid(pid), signal.SIGKILL)
    except ProcessLookupError:
        return "stopped (pid %d, SIGTERM)" % pid
    except PermissionError:
        os.kill(pid, signal.SIGKILL)
    return "killed (pid %d, SIGKILL after %ds grace)" % (pid, grace)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid-file", action="append", default=[], help="PID file (repeatable)")
    ap.add_argument("--night-dir", default=None, help="night folder holding run.pid")
    ap.add_argument("--grace", type=int, default=10)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    files = list(args.pid_file)
    if args.night_dir:
        files.append(os.path.join(args.night_dir, "run.pid"))
    if not files:
        files = sorted(glob.glob(os.path.join("nights", "*", "run.pid")))
    if not files:
        print("watchdog: no pid file, nothing to stop")
        return 0

    rc = 0
    for path in files:
        if not os.path.exists(path):
            print("watchdog: no pid file at %s" % path)
            continue
        try:
            pid = int(open(path, "r", encoding="utf-8").read().strip())
        except (OSError, ValueError):
            print("watchdog: unreadable pid file %s" % path)
            rc = 1
            continue
        print("watchdog: %s: %s" % (os.path.basename(os.path.dirname(path)) or path, stop(pid, args.grace, args.dry_run)))
    return rc


if __name__ == "__main__":
    sys.exit(main())
