#!/usr/bin/env python3
"""
Run ONE extinction case from a case set (JSON list of dicts).

    python run_case.py --cases ../cases/<set>.json --index 3
    python run_case.py --cases ../cases/<set>.json --index all     # all, serially

On Slurm the index comes from SLURM_ARRAY_TASK_ID if --index is omitted.

Search: critical agent fraction at fixed a (default), or critical strain rate
at fixed oxidizer if the case has "search": "strain" (extinction_lib.critical_strain).

Output per case (no shared files, safe for array jobs):
    ../results/<set>/case_<case_id>.csv          one-row result
    ../results/<set>/case_<case_id>.log          every trial
    ../results/<set>/case_<case_id>_solution.yaml   last burning flame
Merge afterwards with merge_results.py.
"""

import argparse
import csv
import json
import logging
import os
import socket
import time
from pathlib import Path

import cantera as ct

from extinction_lib import critical_fraction, critical_strain

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MECH = ROOT / "mechanisms" / "sandiego20161214" / "sandiego20161214.yaml"


def run_one(case, outdir):
    cid = case["case_id"]
    log = logging.getLogger()
    for h in list(log.handlers):
        log.removeHandler(h)
    log.setLevel(logging.INFO)
    fh = logging.FileHandler(outdir / f"case_{cid}.log", mode="w")
    fh.setFormatter(logging.Formatter("%(message)s"))
    log.addHandler(fh)
    log.addHandler(logging.StreamHandler())

    log.info("case %s on %s | Cantera %s | %s", cid, socket.gethostname(),
             ct.__version__, MECH.name)
    log.info("  %s", json.dumps(case))
    t0 = time.time()
    status, res = "ok", {}
    try:
        search = critical_strain if case.get("search") == "strain" else critical_fraction
        res = search(MECH, case, outdir / f"case_{cid}_solution.yaml")
    except Exception as err:                     # record and continue
        status = f"failed: {err}"
        log.info("  FAILED: %s", err)
    row = dict(case)
    row["fuel"] = json.dumps(case["fuel"]) if isinstance(case["fuel"], dict) else case["fuel"]
    if "oxidizer_Y" in row:
        row["oxidizer_Y"] = json.dumps(row["oxidizer_Y"])
    row.update(res)
    row["status"] = status
    row["runtime_s"] = round(time.time() - t0, 1)
    with open(outdir / f"case_{cid}.csv", "w", newline="") as fh2:
        w = csv.DictWriter(fh2, fieldnames=list(row.keys()))
        w.writeheader()
        w.writerow(row)
    log.info("  -> %s X_crit=%s a_crit=%s (%.0f s)", status, res.get("X_crit"),
             res.get("a_crit"), row["runtime_s"])


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cases", required=True, help="case-set JSON file")
    ap.add_argument("--index", default=None,
                    help="case index (0-based) or 'all'; default SLURM_ARRAY_TASK_ID")
    args = ap.parse_args()

    cases_file = Path(args.cases).resolve()
    cases = json.loads(cases_file.read_text())
    outdir = ROOT / "results" / cases_file.stem
    outdir.mkdir(parents=True, exist_ok=True)

    idx = args.index if args.index is not None else os.environ.get("SLURM_ARRAY_TASK_ID")
    if idx is None:
        raise SystemExit("give --index or run as a Slurm array task")
    todo = range(len(cases)) if idx == "all" else [int(idx)]
    for i in todo:
        run_one(cases[i], outdir)


if __name__ == "__main__":
    main()
