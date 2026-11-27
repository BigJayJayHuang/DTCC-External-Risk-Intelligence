#!/usr/bin/env python3
"""Markets to consider for the Kalshi watchlist in one week: liquid markets in that week's candidate list that share a
series with a watchlist market but are not on the watchlist (e.g. the next Fed meeting, another strike of the same
question). Read only: it never edits config/kalshi_watchlist.csv.

    python3 Capstone_Project/prediction_markets/watchlist_todo.py --week 2026-11-16
    python3 Capstone_Project/prediction_markets/watchlist_todo.py --week 2026-11-16 --csv todo.csv
Standard library only; no network.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import watchlist as WL  # noqa: E402

OUT_COLUMNS = ["series_ticker", "watchlist_tickers", "market_ticker", "event_title", "market_title", "prob_as_of",
               "change_7d_pts", "open_interest", "close_time", "kalshi_url"]


def series_of(ticker: str, by_ticker: dict) -> str:
    r = by_ticker.get(ticker)
    return (r or {}).get("series_ticker") or ticker.split("-")[0]


def todo(week: str, watch: list[dict], root: Path = WL.KALSHI_DIR) -> list[dict]:
    path = WL.candidates_path(week, root)
    if path is None:
        raise SystemExit(f"No Kalshi candidate file for the week of {week} under {root}")
    rows = WL.read_rows(path)
    by_ticker = {r["market_ticker"]: r for r in rows}
    on_list = {w["market_ticker"] for w in watch}
    series = {}
    for t in sorted(on_list):
        series.setdefault(series_of(t, by_ticker), []).append(t)
    out = [{**{k: r.get(k, "") for k in OUT_COLUMNS if k != "watchlist_tickers"},
            "watchlist_tickers": "|".join(series[r.get("series_ticker", "")])}
           for r in rows
           if r.get("liquidity_ok") == "Y" and r.get("series_ticker") in series and r["market_ticker"] not in on_list]
    out.sort(key=lambda r: (r["series_ticker"], -(WL.to_float(r["open_interest"]) or 0), r["market_ticker"]))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--week", required=True, help="Monday of a dashboard week, YYYY-MM-DD")
    ap.add_argument("--csv", type=Path, help="also write the list to this CSV")
    a = ap.parse_args(argv)
    rows = todo(a.week, WL.load())
    for r in rows:
        p = WL.to_float(r["prob_as_of"])
        print(f"{r['series_ticker']:<22} {r['market_ticker']:<40} {'' if p is None else f'{p:.0%}':>5}  "
              f"{r['event_title']} / {r['market_title']}")
    print(f"{len(rows)} liquid market(s) in the week of {a.week} share a series with the watchlist but are not on it.")
    if a.csv:
        with a.csv.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=OUT_COLUMNS); w.writeheader(); w.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
