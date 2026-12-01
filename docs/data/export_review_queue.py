#!/usr/bin/env python3
"""Export a weekly review sheet as the queue for the review page (docs/review.html).

Reads Capstone_Project/data/events/review/review_<Monday>.csv (the main sheet of the week, not the *_run_* copies) and
writes docs/data/review_queue_<Monday>.json: one item per proposed event with review_tier required, date_review or
auto (context and duplicate rows are not reviewed here), with its title, cards, would-be S and severity per card,
certainty and reach, independent outlets, sources, evidence quotes and validation flags. Rows that already have a
decision in the sheet are exported with it, so the page shows them as done. docs/data/review_queue_index.json lists the
weeks that have a queue file, for the page's week selector.

Supplementary sheets (a week completed in parts, WEEKLY_RUNBOOK section 1b): --part N reads review_<Monday>_part<N>.csv
and writes review_queue_<Monday>_part<N>.json, listed in the selector as "Week of <Monday> · part N". Its items keep the
Monday as their week; the queue key (<Monday>_part<N>) only names the file. The main sheet and its queue are untouched.

The queue files contain unreviewed AI proposals: they are git-ignored and never published.

    python3 docs/data/export_review_queue.py --week 2026-11-09
    python3 docs/data/export_review_queue.py --week 2026-11-09 --week 2026-11-16
    python3 docs/data/export_review_queue.py --week 2026-11-23 --part 2   # supplementary sheet review_2026-11-23_part2.csv
    python3 docs/data/export_review_queue.py                  # every week with a main or supplementary review sheet
Then review with docs/review.html, "Export decisions", and apply the file with
    python -m validation.apply_review_decisions --decisions <file> --sheet data/events/review/review_<Monday>.csv --dry-run
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REVIEW = ROOT / "Capstone_Project" / "data" / "events" / "review"
OUT_DIR = Path(__file__).resolve().parent
TIERS = ("required", "date_review", "auto")


def _json(s, default):
    try:
        return json.loads(s) if s else default
    except ValueError:
        return default


def queue_key(week: str, part: int | None = None) -> str:
    return f"{week}_part{part}" if part else week


def queue_label(week: str, part: int | None = None) -> str:
    return f"Week of {week}" + (f" · part {part}" if part else "")


def item(r: dict, week: str, key: str | None = None) -> dict:
    sev = _json(r.get("would_be_severity"), {})
    sources = [{"headline": s.get("headline", ""), "outlet": s.get("outlet", ""), "url": s.get("url", ""),
                "tier": s.get("source_tier", ""), "scope": s.get("content_scope", "")} for s in _json(r.get("sources"), [])]
    return {"id": r["proposed_event_id"], "week": week, "queue": key or week, "title": r["title"],
            "card_ids": [c for c in (r.get("card_ids") or "").split("|") if c],
            "S": int(r["would_be_S"]) if (r.get("would_be_S") or "").isdigit() else None,
            "severity": {k: v for k, v in sev.items()} if isinstance(sev, dict) else {},
            "tier": r.get("review_tier", ""), "certainty": r.get("certainty", ""), "reach": r.get("reach", ""),
            "reach_basis": r.get("reach_basis", ""), "announced": r.get("announced_date", ""), "effect": r.get("effect_date", ""),
            "confidence": r.get("confidence", ""), "flags": _json(r.get("validate_flags"), []),
            "evidence": _json(r.get("evidence_quotes"), []), "outlets": r.get("independent_outlets", ""),
            "sources": sources, "same_as_event_id": r.get("same_as_event_id", ""),
            "sheet_decision": r.get("decision", ""), "sheet_reviewer": r.get("reviewer", "")}


def sheet_path(week: str, review_dir: Path = REVIEW, part: int | None = None) -> Path:
    return review_dir / f"review_{queue_key(week, part)}.csv"


SHEET_NAME = re.compile(r"review_(\d{4}-\d{2}-\d{2})(?:_part(\d+))?\.csv")
QUEUE_NAME = re.compile(r"review_queue_(\d{4}-\d{2}-\d{2}(?:_part\d+)?)\.json")


def sheet_weeks(review_dir: Path = REVIEW) -> list[tuple[str, int | None]]:
    """(Monday, part) of every main sheet (part None) and supplementary sheet review_<Monday>_part<N>.csv."""
    return sorted(((m.group(1), int(m.group(2)) if m.group(2) else None) for p in review_dir.glob("review_*.csv")
                   if (m := SHEET_NAME.fullmatch(p.name))), key=lambda x: (x[0], x[1] or 0))


def build(week: str, review_dir: Path = REVIEW, part: int | None = None) -> dict:
    date.fromisoformat(week)
    if part is not None and part < 2:
        raise SystemExit("--part is for supplementary sheets: 2 or higher (part 1 is the main sheet)")
    path = sheet_path(week, review_dir, part)
    if not path.exists():
        raise SystemExit(f"No review sheet for the week of {week} ({path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}). "
                         f"Run the weekly news run for that week first (python -m validation.weekly_news_run --week {week}).")
    with path.open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r.get("review_tier") in TIERS]
    key = queue_key(week, part)
    return {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "week": week, "part": part,
            "queue": key, "label": queue_label(week, part),
            "sheet": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
            "tiers": list(TIERS), "items": [item(r, week, key) for r in rows]}


def write_index(out_dir: Path = OUT_DIR) -> list[str]:
    """weeks: queue keys, newest first (a week's supplementary part before its main sheet); labels: selector text."""
    weeks = sorted((m.group(1) for p in out_dir.glob("review_queue_*.json") if (m := QUEUE_NAME.fullmatch(p.name))), reverse=True)
    labels = {}
    for k in weeks:
        w, _, part = k.partition("_part")
        labels[k] = queue_label(w, int(part) if part else None)
    (out_dir / "review_queue_index.json").write_text(json.dumps({"weeks": weeks, "labels": labels}, indent=1, ensure_ascii=False) + "\n",
                                                     encoding="utf-8")
    return weeks


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--week", action="append", help="Monday, YYYY-MM-DD (repeatable); default: every main and supplementary sheet")
    ap.add_argument("--part", type=int, help="supplementary sheet review_<Monday>_part<N>.csv (N >= 2) instead of the main sheet")
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    ap.add_argument("--review-dir", type=Path, default=REVIEW)
    a = ap.parse_args(argv)
    targets = [(w, a.part) for w in a.week] if a.week else sheet_weeks(a.review_dir)
    for w, part in targets:
        data = build(w, a.review_dir, part)
        out = a.out_dir / f"review_queue_{data['queue']}.json"
        out.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        tiers = {t: sum(i["tier"] == t for i in data["items"]) for t in TIERS}
        print(f"{out}: {len(data['items'])} items {tiers}")
    print("weeks with a queue:", write_index(a.out_dir))


if __name__ == "__main__":
    main()
