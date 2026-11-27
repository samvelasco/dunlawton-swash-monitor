#!/usr/bin/env python3
"""
Bridge between the Dunlawton South camera workflow and the dashboard.

Reads the distance table written by extract_lines_make_excel_overlay_V3.py
(water_wet_distance_meters.xlsx), picks the closest point of the swash line
(water) and of the swash limit (wet) to the driving lane edge, applies the
status thresholds, and writes ../data/latest_status.json for the Live tab.

Distances must be metres SEAWARD of the lane edge (positive = water is away
from the lane edge, negative = water is past it). If your table has the
opposite sign, add --flip.

Examples
  python publish_status.py --input "C:/path/water_wet_distance_meters.xlsx"
  python publish_status.py --input table.xlsx --image-time "2026-11-23 11:10"
  python publish_status.py --input table.xlsx --push      # commit and push (GitHub Pages)
"""
import argparse, json, os, subprocess, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pandas as pd

WATER_COL = "water_lateral_distance_m"   # swash line
WET_COL = "wet_lateral_distance_m"       # swash limit


def status_for(d):
    # same rule as the manuscript and the dashboard
    return "Distant" if d > 14 else "Approaching" if d > 7 else "Near" if d > 0 else "Inundated"


def write_status(dashboard_dir, line, limit, image_time_utc=None):
    """Write data/latest_status.json. line/limit are metres seaward of the lane edge."""
    vals = [v for v in (line, limit) if v is not None]
    if not vals:
        raise ValueError("no distances")
    status = status_for(min(vals))
    t = image_time_utc or datetime.now(timezone.utc)
    out = {
        "updated": t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "swash_line_m": None if line is None else round(line, 1),
        "swash_limit_m": None if limit is None else round(limit, 1),
        "status": status,
    }
    path = os.path.abspath(os.path.join(dashboard_dir, "data", "latest_status.json"))
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, indent=1)
    os.replace(tmp, path)             # atomic, so the page never reads a half-written file
    return out, path


def push(path, message):
    d = os.path.dirname(path)
    run = lambda *c: subprocess.run(c, cwd=d, check=True)
    run("git", "add", "latest_status.json")
    run("git", "commit", "-m", message)
    run("git", "push")


def closest(df, col, flip):
    s = pd.to_numeric(df[col], errors="coerce").dropna()
    if s.empty:
        return None
    s = -s if flip else s
    return float(s.min())          # closest approach to the lane edge


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True, help="distance table (.xlsx or .csv)")
    ap.add_argument("--dashboard-dir", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."),
                    help="dashboard folder (default: the folder above this script)")
    ap.add_argument("--image-time", help='local time of the camera image, e.g. "2026-11-23 11:10" (EDT/EST). Default: now')
    ap.add_argument("--flip", action="store_true", help="table distances are positive landward; flip the sign")
    ap.add_argument("--push", action="store_true", help="git add, commit and push data/latest_status.json")
    a = ap.parse_args()

    df = pd.read_excel(a.input) if a.input.lower().endswith((".xlsx", ".xls")) else pd.read_csv(a.input)
    for c in (WATER_COL, WET_COL):
        if c not in df.columns:
            sys.exit(f"Column '{c}' not found in {a.input}. Columns: {list(df.columns)}")

    line, limit = closest(df, WATER_COL, a.flip), closest(df, WET_COL, a.flip)
    if line is None and limit is None:
        sys.exit("No distances found in the table; nothing written.")

    t = None
    if a.image_time:
        t = datetime.strptime(a.image_time, "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("America/New_York"))
    out, path = write_status(a.dashboard_dir, line, limit, t)
    print(f"{out['status']}: swash line {out['swash_line_m']} m, swash limit {out['swash_limit_m']} m -> {path}")
    if a.push:
        push(path, f"Status {out['status']} {out['updated']}")


if __name__ == "__main__":
    main()
