#!/usr/bin/env python3
"""Analyst approval of 'In the headlines' stories (same pattern as the Kalshi watchlist).

config/headlines_approved.csv has one row per decided story:
  week, cluster_id, story_id, display_title, why_it_matters, risk_family, risk_subfamily, line_tag, related_card_ids,
  kalshi_ticker, approved, added_by, added_on
approved: Y = publish; N = looked at and declined (headlines_todo.py then stops listing it); blank = draft.
story_id is optional: give the same id when the same story is approved in two weeks (the 30-day strip merges them).

    python3.13 Capstone_Project/headlines/approvals.py check
Rules: week a Monday with a candidate file; cluster_id one of that week's candidates; one row per (week, cluster_id);
for approved rows a display_title of at most 10 words, why_it_matters one sentence, risk_family one of the 12 DTCC families
and risk_subfamily allowed for it, line_tag a dashboard line or DTCC-wide, added_by; on any row related_card_ids known
cards, kalshi_ticker on prediction_markets/config/kalshi_watchlist.csv, added_on YYYY-MM-DD; at most 5 approved per week.
Standard library only; no network.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hl_core as C  # noqa: E402

APPROVED = HERE / "config" / "headlines_approved.csv"
COLUMNS = ["week", "cluster_id", "story_id", "display_title", "why_it_matters", "risk_family", "risk_subfamily", "line_tag",
           "related_card_ids", "kalshi_ticker", "approved", "added_by", "added_on"]
DTCC_WIDE = "DTCC-wide"
MAX_PER_WEEK = 5
MAX_TITLE_WORDS = 10

_wspec = importlib.util.spec_from_file_location("kalshi_watchlist_for_headlines", C.PROJECT / "prediction_markets" / "watchlist.py")
WL = importlib.util.module_from_spec(_wspec); _wspec.loader.exec_module(WL)     # families, sub-families, lines, cards, tickers
FAMILIES, SUBFAMILIES, LINES = WL.FAMILIES, WL.SUBFAMILIES, WL.LINES
LINE_TAGS = set(LINES) | {DTCC_WIDE}


def split(v):
    return WL.split(v)


def load(path: Path = APPROVED) -> list[dict]:
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path}: missing columns {missing}")
        return [{k: (r.get(k) or "").strip() for k in COLUMNS} for r in reader]


def candidate_ids(week: str, root: Path = C.DATA_DIR) -> set[str] | None:
    p = Path(root) / week / "headline_candidates.csv"
    if not p.exists():
        return None
    with p.open(encoding="utf-8", newline="") as f:
        return {r["cluster_id"] for r in csv.DictReader(f)}


def watchlist_tickers(path: Path | None = None) -> set[str]:
    return {r["market_ticker"] for r in WL.load(path or WL.WATCHLIST)}


def word_count(s: str) -> int:
    return len(re.findall(r"\S+", s or ""))


def sentences(s: str) -> int:
    s = (s or "").strip()
    return len([x for x in re.split(r"(?<=[.!?])\s+(?=[\"'“(A-Z0-9])", s) if x.strip()]) if s else 0


def errors(rows: list[dict], card_ids: set[str] | None = None, tickers: set[str] | None = None, candidates=None) -> list[str]:
    """candidates: week -> set of cluster_ids, or None when the week has no candidate file (default: data/headlines)."""
    card_ids = WL.known_card_ids() if card_ids is None else card_ids
    tickers = watchlist_tickers() if tickers is None else tickers
    candidates = candidates or candidate_ids
    cache: dict[str, set | None] = {}
    errs, seen, per_week = [], set(), {}
    for n, r in enumerate(rows, start=2):
        wk, cid = r.get("week", ""), r.get("cluster_id", "")
        tag = f"line {n} ({wk or 'no week'} {cid or 'no cluster_id'})"
        try:
            C.monday(wk)
        except ValueError:
            errs.append(f"{tag}: week '{wk}' is not a Monday (YYYY-MM-DD)")
            wk = None
        if wk is not None:
            if wk not in cache:
                cache[wk] = candidates(wk)
            ids = cache[wk]
            if ids is None:
                errs.append(f"{tag}: no headline_candidates.csv for the week of {wk}")
            elif cid not in ids:
                errs.append(f"{tag}: cluster_id is not one of that week's candidates")
        if not cid:
            errs.append(f"{tag}: cluster_id is empty")
        if (wk, cid) in seen:
            errs.append(f"{tag}: listed twice")
        seen.add((wk, cid))
        ap = r.get("approved", "")
        if ap not in ("Y", "N", ""):
            errs.append(f"{tag}: approved must be Y, N or blank")
        sid = r.get("story_id", "")
        if sid and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", sid):
            errs.append(f"{tag}: story_id '{sid}' may use letters, digits, _ . - only")
        title = r.get("display_title", "")
        if word_count(title) > MAX_TITLE_WORDS:
            errs.append(f"{tag}: display_title has {word_count(title)} words (at most {MAX_TITLE_WORDS})")
        fam, sub = r.get("risk_family", ""), r.get("risk_subfamily", "")
        if fam and fam not in FAMILIES:
            errs.append(f"{tag}: risk_family '{fam}' is not one of the 12 DTCC families")
        elif sub and sub not in SUBFAMILIES.get(fam, set()):
            errs.append(f"{tag}: risk_subfamily '{sub}' is not allowed for {fam or 'an empty family'}")
        lt = r.get("line_tag", "")
        if lt and lt not in LINE_TAGS:
            errs.append(f"{tag}: line_tag '{lt}' must be a dashboard line ({', '.join(sorted(LINES))}) or {DTCC_WIDE}")
        unknown = [c for c in split(r.get("related_card_ids")) if c not in card_ids]
        if unknown:
            errs.append(f"{tag}: unknown related_card_ids {unknown}")
        tk = r.get("kalshi_ticker", "")
        if tk and tk not in tickers:
            errs.append(f"{tag}: kalshi_ticker '{tk}' is not on kalshi_watchlist.csv")
        if r.get("added_on"):
            try:
                date.fromisoformat(r["added_on"])
            except ValueError:
                errs.append(f"{tag}: added_on '{r['added_on']}' is not YYYY-MM-DD")
        if ap == "Y":
            if not title:
                errs.append(f"{tag}: approved rows need a display_title")
            why = r.get("why_it_matters", "")
            if not why:
                errs.append(f"{tag}: approved rows need why_it_matters")
            elif sentences(why) != 1:
                errs.append(f"{tag}: why_it_matters must be one sentence")
            if not fam:
                errs.append(f"{tag}: approved rows need a risk_family")
            if not lt:
                errs.append(f"{tag}: approved rows need a line_tag")
            if not r.get("added_by"):
                errs.append(f"{tag}: approved rows need added_by")
            if wk:
                per_week[wk] = per_week.get(wk, 0) + 1
    for wk, k in sorted(per_week.items()):
        if k > MAX_PER_WEEK:
            errs.append(f"week {wk}: {k} approved headlines (at most {MAX_PER_WEEK})")
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["check"])
    ap.add_argument("--file", type=Path, default=APPROVED)
    a = ap.parse_args(argv)
    rows = load(a.file)
    errs = errors(rows)
    for e in errs:
        print("ERROR", e)
    print(f"{a.file.name}: {len(rows)} rows, {sum(r['approved'] == 'Y' for r in rows)} approved: "
          f"{'OK' if not errs else str(len(errs)) + ' error(s)'}")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
