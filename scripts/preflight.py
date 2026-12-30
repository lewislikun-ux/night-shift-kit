#!/usr/bin/env python3
"""Night Shift preflight: the budget block and gate your scheduler injects.

    python3 scripts/preflight.py [--dir DIR]

Reads config.json (caps, thresholds, usage source) and prints plain text:
  - the provider's month / week / 5-hour usage
  - GATE: OPEN or GATE: CLOSED (with reasons)
  - how many nights exist and the last two morning lines
  - tonight's ceiling and window

Exit 0 even when a source fails: a preflight that dies must not stop the night.
No secrets are printed.

Usage source: set `usage_cmd` (a shell command that prints the usage JSON) or
`usage_file` (path to a JSON file). Shape:
  {"month_used": 3.05, "month_cap": 70.0,
   "week_used": 3.05, "week_cap": 35.0,
   "five_hour_used": 0.29, "five_hour_cap": 14.0}
Any field may be null or missing.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import subprocess
import sys
from datetime import datetime

DEFAULTS = {
    "name": "Night Shift",
    "currency": "$",
    "provider": "your LLM plan",
    "ceiling_per_night": 1.50,
    "window": "20:30-07:00",
    "gate": {"month_pct": 85, "week_pct": 80, "five_hour_pct": 50},
    "usage_file": "usage.json",
    "usage_cmd": None,
    "on_missing_usage": "open",
    "nights_dir": "nights",
}


def load_config(directory: str) -> dict:
    cfg = dict(DEFAULTS)
    path = os.path.join(directory, "config.json")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as fh:
            user = json.load(fh)
        gate = dict(DEFAULTS["gate"])
        gate.update(user.get("gate") or {})
        cfg.update(user)
        cfg["gate"] = gate
    return cfg


def load_usage(directory: str, cfg: dict):
    """Return (usage dict or None, error string or None)."""
    try:
        if cfg.get("usage_cmd"):
            res = subprocess.run(
                cfg["usage_cmd"], shell=True, capture_output=True, text=True, timeout=30
            )
            if res.returncode != 0:
                return None, "usage command exited %d" % res.returncode
            return json.loads(res.stdout), None
        path = cfg.get("usage_file") or "usage.json"
        if not os.path.isabs(path):
            path = os.path.join(directory, path)
        if not os.path.exists(path):
            return None, "no usage file (%s)" % os.path.basename(path)
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh), None
    except Exception as exc:  # noqa: BLE001
        return None, "usage unavailable (%s)" % type(exc).__name__


def pct(used, cap):
    try:
        used, cap = float(used), float(cap)
        return used / cap * 100.0 if cap > 0 else None
    except (TypeError, ValueError):
        return None


def fmt_num(x, fmt="%.2f"):
    try:
        return fmt % float(x)
    except (TypeError, ValueError):
        return "n/a"


def recent_nights(directory: str, nights_dir: str):
    paths = sorted(glob.glob(os.path.join(directory, nights_dir, "*", "record.md")))
    out = []
    for p in paths[-2:]:
        try:
            txt = open(p, "r", encoding="utf-8").read()
        except OSError:
            continue
        m = re.search(r"^\*\*Morning line:\*\*\s*(.+)$", txt, re.M)
        out.append((os.path.basename(os.path.dirname(p)), (m.group(1).strip() if m else "")))
    return len(paths), out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=os.getcwd(), help="night shift folder (default: cwd)")
    args = ap.parse_args()
    directory = os.path.abspath(args.dir)
    cfg = load_config(directory)

    now = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    cur = cfg["currency"]
    lines = ["NIGHT SHIFT PREFLIGHT - " + now]

    usage, err = load_usage(directory, cfg)
    reasons = []
    if usage:
        mp = pct(usage.get("month_used"), usage.get("month_cap"))
        wp = pct(usage.get("week_used"), usage.get("week_cap"))
        fp = pct(usage.get("five_hour_used"), usage.get("five_hour_cap"))
        lines.append(
            "%s: month %s%s of %s%s (%s%%) | week %s of %s (%s%%) | 5-hour %s of %s (%s%%)"
            % (
                cfg["provider"],
                cur, fmt_num(usage.get("month_used")), cur, fmt_num(usage.get("month_cap")),
                fmt_num(mp, "%.1f"),
                fmt_num(usage.get("week_used")), fmt_num(usage.get("week_cap"), "%.0f"),
                fmt_num(wp, "%.1f"),
                fmt_num(usage.get("five_hour_used")), fmt_num(usage.get("five_hour_cap"), "%.0f"),
                fmt_num(fp, "%.1f"),
            )
        )
        g = cfg["gate"]
        if mp is not None and mp >= g["month_pct"]:
            reasons.append("month %.0f%% >= %.0f%%" % (mp, g["month_pct"]))
        if wp is not None and wp >= g["week_pct"]:
            reasons.append("week %.0f%% >= %.0f%%" % (wp, g["week_pct"]))
        if fp is not None and fp >= g["five_hour_pct"]:
            reasons.append("5-hour %.0f%% >= %.0f%%" % (fp, g["five_hour_pct"]))
    else:
        lines.append("%s: %s" % (cfg["provider"], err or "usage unavailable"))

    if reasons:
        gate = "GATE: CLOSED (%s)" % "; ".join(reasons)
    elif usage:
        gate = "GATE: OPEN"
    elif cfg.get("on_missing_usage") == "closed":
        gate = "GATE: CLOSED (usage unavailable)"
    else:
        gate = "GATE: OPEN (usage unavailable)"
    lines.append(gate)

    n, recent = recent_nights(directory, cfg["nights_dir"])
    lines.append("Nights so far: %d" % n)
    if recent:
        for date, line in recent:
            lines.append("Last night %s: %s" % (date, line or "(no morning line)"))
    else:
        lines.append("Last night: none")

    lines.append(
        "Tonight: ceiling %s%s | window %s (hard stop at window end)."
        % (cur, fmt_num(cfg["ceiling_per_night"]), cfg["window"])
    )
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
