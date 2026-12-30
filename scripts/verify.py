#!/usr/bin/env python3
"""Check a night's record before the night counts.

    python3 scripts/verify.py nights/2026-12-30 [--dir DIR]

Exit 0 when every check passes:
  - record.md exists, frontmatter has night, status (done|quiet) and check: pass
  - the morning line, spent line and went-public line are filled in
  - for status: done, the Artifact line names a path that exists in the night folder
    (or says none, for a quiet night)
"""
from __future__ import annotations

import argparse
import os
import re
import sys


def frontmatter(text: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    out = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip()
    return out


def field(text: str, label: str):
    m = re.search(r"^\*\*%s:\*\*\s*(.*)$" % re.escape(label), text, re.M)
    return m.group(1).strip() if m else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("night", help="path to the night folder, e.g. nights/2026-12-30")
    ap.add_argument("--dir", default=os.getcwd(), help="night shift folder (default: cwd)")
    args = ap.parse_args()
    root = os.path.abspath(args.dir)
    night_dir = args.night if os.path.isabs(args.night) else os.path.join(root, args.night)
    record = os.path.join(night_dir, "record.md")
    date = os.path.basename(os.path.normpath(night_dir))

    problems = []
    if not os.path.exists(record):
        print("FAIL record missing: %s" % record)
        return 1
    text = open(record, "r", encoding="utf-8").read()
    fm = frontmatter(text)

    if fm.get("night") != date:
        problems.append("frontmatter night is %r, folder is %r" % (fm.get("night"), date))
    status = fm.get("status")
    if status not in ("done", "quiet"):
        problems.append("status is %r (want done or quiet)" % status)
    if fm.get("check") != "pass":
        problems.append("check is %r (want pass)" % fm.get("check"))

    for label in ("Morning line", "Spent", "Went public"):
        val = field(text, label)
        if not val:
            problems.append("missing %s line" % label)
        elif "<" in val or "YYYY" in val:
            problems.append("%s still has a placeholder: %r" % (label, val))

    if status == "done":
        m = re.search(r"^\s*-\s*\*\*Artifact:\*\*\s*(.+)$", text, re.M)
        if not m:
            problems.append("status done but no Artifact line")
        else:
            line = m.group(1)
            paths = re.findall(r"`([^`]+)`", line)
            if not paths:
                problems.append("Artifact line names no path in backticks")
            elif "none" not in line.lower():
                found = any(
                    os.path.exists(os.path.join(night_dir, p)) or os.path.exists(os.path.join(root, p))
                    for p in paths
                )
                if not found:
                    problems.append("artifact not found: %s" % ", ".join(paths))

    if problems:
        for p in problems:
            print("FAIL " + p)
        return 1
    print("PASS %s: status=%s check=pass" % (date, status))
    return 0


if __name__ == "__main__":
    sys.exit(main())
