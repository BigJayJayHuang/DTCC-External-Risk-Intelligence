#!/usr/bin/env python3
"""The top 15 'In the headlines' candidates of a week that are not decided yet (no Y or N row in
config/headlines_approved.csv). Read only: it never edits the approvals file.

    python3.13 Capstone_Project/headlines/headlines_todo.py --week 2026-11-16 [--n 15] [--all]
Standard library only; no network.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hl_core as C  # noqa: E402
import approvals as A  # noqa: E402


def load_candidates(week: str, root: Path = C.DATA_DIR) -> list[dict]:
    p = Path(root) / week / "headline_candidates.csv"
    if not p.exists():
        raise SystemExit(f"No candidates for the week of {week}: run collect_headlines.py --week {week} first")
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def todo(week: str, approved_rows: list[dict], root: Path = C.DATA_DIR, n: int = 15, include_decided=False) -> list[dict]:
    decided = {r["cluster_id"] for r in approved_rows if r["week"] == week and r["approved"] in ("Y", "N")}
    rows = [r for r in load_candidates(week, root) if include_decided or r["cluster_id"] not in decided]
    return rows[:n]


def fmt(r: dict, k: int) -> str:
    g = r["gdelt_outlets"] or "–"
    p = f"{float(r['peak_vs_prior']):.1f}×" if r["peak_vs_prior"] else "–"
    dates = r["first_seen"][5:] + ("" if r["first_seen"] == r["last_seen"] else "→" + r["last_seen"][5:])
    return (f"{k:>2}. {r['cluster_id']}  outlets {r['outlets']:>3}  gdelt {g:>4}  peak/prior {p:>6}  peak {r['peak_day'][5:] or '–':>5}"
            f"  {dates:<11}  {r['top_headline']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--week", required=True)
    ap.add_argument("--n", type=int, default=15)
    ap.add_argument("--all", action="store_true", help="include decided candidates")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    rows = todo(a.week, A.load(), n=a.n, include_decided=a.all)
    if a.json:
        print(json.dumps(rows, indent=1, ensure_ascii=False))
        return 0
    for k, r in enumerate(rows, 1):
        print(fmt(r, k))
    print(f"{len(rows)} undecided candidate(s) shown for the week of {a.week}. Approve in {A.APPROVED.relative_to(C.PROJECT.parent)} "
          f"(approved Y, or N to decline), then: python3.13 Capstone_Project/headlines/approvals.py check")
    return 0


if __name__ == "__main__":
    sys.exit(main())
