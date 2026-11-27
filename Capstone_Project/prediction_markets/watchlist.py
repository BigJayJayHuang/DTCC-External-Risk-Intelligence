#!/usr/bin/env python3
"""Kalshi watchlist: the analyst-approved mapping of Kalshi markets to DTCC risk families, business lines and cards.

config/kalshi_watchlist.csv has one row per market_ticker:
  market_ticker, risk_family, risk_subfamily, business_lines, related_card_ids, placement, why_it_matters, approved,
  added_by, added_on
The dashboard export uses only this file (rows with approved == "Y"; --kalshi-drafts also shows the others, marked
draft). The mapping columns in the weekly data/kalshi/<Monday>/kalshi_candidates*.csv files are reference only.

Weekly candidate files (kalshi_candidates.py writes them, point in time as of that week's Sunday close):
  data/kalshi/<Monday>/kalshi_candidates.csv             full list, git-ignored (several MB per week)
  data/kalshi/<Monday>/kalshi_candidates_committed.csv   committed subset: rows with liquidity_ok == Y or on the watchlist
Readers use the full file when it is present, otherwise the committed subset.

    python3 Capstone_Project/prediction_markets/watchlist.py check                       # validate the watchlist
    python3 Capstone_Project/prediction_markets/watchlist.py reduce --week 2026-11-02     # (re)write the committed subset
Standard library only; no network.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
REPO = PROJECT.parent
WATCHLIST = HERE / "config" / "kalshi_watchlist.csv"
KALSHI_DIR = PROJECT / "data" / "kalshi"
FULL, COMMITTED = "kalshi_candidates.csv", "kalshi_candidates_committed.csv"
CARD_LINES = PROJECT / "results" / "scoring" / "v1.3_indicator" / "config" / "card_lines.csv"
COLUMNS = ["market_ticker", "risk_family", "risk_subfamily", "business_lines", "related_card_ids", "placement",
           "why_it_matters", "approved", "added_by", "added_on"]
PLACEMENTS = {"card", "horizon", "both"}
ALL_LINES = "All"
BIG_MOVE_PTS = 15.0          # |7-day change| in percentage points that marks a "Big move" (either direction)

_spec = importlib.util.spec_from_file_location("validate_output_taxonomy", REPO / "docs" / "data" / "validate_output.py")
_VO = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_VO)      # one source for families and lines
FAMILIES, SUBFAMILIES, LINES = _VO.FAMILIES, _VO.SUBFAMILIES, _VO.LINES


def split(v: str | None) -> list[str]:
    return [x.strip() for x in (v or "").split("|") if x.strip()]


def to_float(v):
    try:
        return None if v in (None, "") else float(v)
    except ValueError:
        return None


def load(path: Path = WATCHLIST) -> list[dict]:
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path}: missing columns {missing}")
        return [{k: (r.get(k) or "").strip() for k in COLUMNS} for r in reader]


def known_card_ids(path: Path = CARD_LINES) -> set[str]:
    with Path(path).open(encoding="utf-8", newline="") as f:
        return {r["card_id"] for r in csv.DictReader(f)}


def errors(rows: list[dict], card_ids: set[str] | None = None) -> list[str]:
    """Watchlist rules: one row per ticker; risk_family one of the 12; risk_subfamily allowed for its family;
    business_lines "All" or a |-list of dashboard lines; related_card_ids known; placement card / horizon / both, and
    card / both needs a related card; approved Y or blank; added_on an ISO date when given."""
    card_ids = known_card_ids() if card_ids is None else card_ids
    errs, seen = [], set()
    for n, r in enumerate(rows, start=2):                       # line numbers as in the file (header is line 1)
        t = r.get("market_ticker", "")
        tag = f"line {n} ({t or 'no ticker'})"
        if not t:
            errs.append(f"{tag}: market_ticker is empty")
        elif t in seen:
            errs.append(f"{tag}: market_ticker listed twice")
        seen.add(t)
        fam, sub = r.get("risk_family", ""), r.get("risk_subfamily", "")
        if fam not in FAMILIES:
            errs.append(f"{tag}: risk_family '{fam}' is not one of the 12 DTCC families")
        elif sub and sub not in SUBFAMILIES.get(fam, set()):
            errs.append(f"{tag}: risk_subfamily '{sub}' is not allowed for {fam}")
        lines = split(r.get("business_lines"))
        if lines != [ALL_LINES] and (not lines or any(x not in LINES for x in lines) or len(set(lines)) != len(lines)):
            errs.append(f"{tag}: business_lines '{r.get('business_lines')}' must be All or a |-list of dashboard lines")
        unknown = [c for c in split(r.get("related_card_ids")) if c not in card_ids]
        if unknown:
            errs.append(f"{tag}: unknown related_card_ids {unknown}")
        pl = r.get("placement", "")
        if pl not in PLACEMENTS:
            errs.append(f"{tag}: placement '{pl}' is not one of {sorted(PLACEMENTS)}")
        elif pl in ("card", "both") and not split(r.get("related_card_ids")):
            errs.append(f"{tag}: placement {pl} needs at least one related card")
        if r.get("approved", "") not in ("Y", ""):
            errs.append(f"{tag}: approved must be Y or blank")
        if r.get("added_on"):
            try:
                date.fromisoformat(r["added_on"])
            except ValueError:
                errs.append(f"{tag}: added_on '{r['added_on']}' is not YYYY-MM-DD")
    return errs


def candidates_path(week: str, root: Path = KALSHI_DIR) -> Path | None:
    """The week's full candidate file if present, else the committed subset, else None (no Kalshi data that week)."""
    for name in (FULL, COMMITTED):
        p = Path(root) / week / name
        if p.exists():
            return p
    return None


def read_rows(path: Path) -> list[dict]:
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def big_move(prob, prob_7d_before, change_pts=None) -> bool:
    """|7-day change| >= 15 points, or the probability crossed 50% within the 7 days (at or above 0.5 counts as above)."""
    p, p7 = to_float(prob), to_float(prob_7d_before)
    ch = to_float(change_pts)
    if ch is None and p is not None and p7 is not None:
        ch = (p - p7) * 100
    if ch is not None and abs(ch) >= BIG_MOVE_PTS - 1e-9:
        return True
    return p is not None and p7 is not None and (p >= 0.5) != (p7 >= 0.5)


def write_committed(week: str, tickers: set[str], root: Path = KALSHI_DIR) -> tuple[Path, int, int]:
    """Write <week>/kalshi_candidates_committed.csv from the full file: rows with liquidity_ok == Y or on the watchlist."""
    src = Path(root) / week / FULL
    with src.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields, rows = reader.fieldnames, list(reader)
    keep = [r for r in rows if r.get("liquidity_ok") == "Y" or r.get("market_ticker") in tickers]
    out = Path(root) / week / COMMITTED
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(keep)
    return out, len(keep), len(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="validate config/kalshi_watchlist.csv")
    red = sub.add_parser("reduce", help="write kalshi_candidates_committed.csv for a week from the full file")
    red.add_argument("--week", action="append", required=True)
    a = ap.parse_args(argv)
    rows = load()
    errs = errors(rows)
    if a.cmd == "check":
        for e in errs:
            print("ERROR", e)
        print(f"{WATCHLIST.relative_to(REPO)}: {len(rows)} rows, {sum(r['approved'] == 'Y' for r in rows)} approved: "
              f"{'OK' if not errs else str(len(errs)) + ' error(s)'}")
        return 1 if errs else 0
    tickers = {r["market_ticker"] for r in rows}
    for w in a.week:
        out, kept, total = write_committed(w, tickers)
        print(f"{out.relative_to(REPO)}: {kept} of {total} rows (liquidity_ok == Y or on the watchlist)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
