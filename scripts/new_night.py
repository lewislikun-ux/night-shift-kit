#!/usr/bin/env python3
"""Start a night: create nights/<date>/record.md from the template.

    python3 scripts/new_night.py [--date YYYY-MM-DD] [--dir DIR] [--force]

Also creates LEDGER.md from templates/ledger.md when missing. Refuses to
overwrite an existing record unless --force is given.
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date as date_cls


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=date_cls.today().isoformat(), help="YYYY-MM-DD (default: today)")
    ap.add_argument("--dir", default=os.getcwd(), help="night shift folder (default: cwd)")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    root = os.path.abspath(args.dir)
    tpl_record = os.path.join(root, "templates", "record.md")
    tpl_ledger = os.path.join(root, "templates", "ledger.md")
    if not os.path.exists(tpl_record):
        print("no template at %s" % tpl_record)
        return 1

    night_dir = os.path.join(root, "nights", args.date)
    os.makedirs(night_dir, exist_ok=True)
    record_path = os.path.join(night_dir, "record.md")
    if os.path.exists(record_path) and not args.force:
        print("record already exists: %s" % record_path)
        return 1
    with open(tpl_record, "r", encoding="utf-8") as fh:
        body = fh.read().replace("YYYY-MM-DD", args.date)
    with open(record_path, "w", encoding="utf-8") as fh:
        fh.write(body)

    ledger_path = os.path.join(root, "LEDGER.md")
    if not os.path.exists(ledger_path) and os.path.exists(tpl_ledger):
        with open(tpl_ledger, "r", encoding="utf-8") as fh:
            ledger = fh.read()
        with open(ledger_path, "w", encoding="utf-8") as fh:
            fh.write(ledger)
        print("created: %s" % ledger_path)

    print("created: %s" % record_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
