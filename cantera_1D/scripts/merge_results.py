#!/usr/bin/env python3
"""
Merge per-case CSVs of one case set into one table.

    python merge_results.py ch4_n2_calibration
-> ../results/<set>.csv  (sorted by case_id); lists missing/failed cases.
No Cantera needed.
"""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    name = sys.argv[1]
    cases = json.loads((ROOT / "cases" / f"{name}.json").read_text())
    rdir = ROOT / "results" / name
    rows, missing = [], []
    for c in cases:
        p = rdir / f"case_{c['case_id']}.csv"
        if p.exists():
            with open(p) as fh:
                rows.extend(csv.DictReader(fh))
        else:
            missing.append(c["case_id"])
    if not rows:
        raise SystemExit("no results found")
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    out = ROOT / "results" / f"{name}.csv"
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["case_id"]))
    failed = [r["case_id"] for r in rows if r.get("status") != "ok"]
    print(f"{len(rows)}/{len(cases)} cases -> {out}")
    print("missing:", missing or "none")
    print("failed:", failed or "none")
