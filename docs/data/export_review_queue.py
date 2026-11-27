#!/usr/bin/env python3
"""Export a weekly review sheet as the queue for the review page (docs/review.html).

Reads Capstone_Project/data/events/review/review_<Monday>.csv (the main sheet of the week, not the *_run_* copies) and
writes docs/data/review_queue_<Monday>.json: one item per proposed event with review_tier required, date_review or
auto (context and duplicate rows are not reviewed here), with its title, cards, would-be S and severity per card,
certainty and reach, independent outlets, sources, evidence quotes and validation flags. Rows that already have a
decision in the sheet are exported with it, so the page shows them as done. docs/data/review_queue_index.json lists the
weeks that have a queue file, for the page's week selector.

The queue files contain unreviewed AI proposals: they are git-ignored and never published.

    python3 docs/data/export_review_queue.py --week 2026-11-09
    python3 docs/data/export_review_queue.py --week 2026-11-09 --week 2026-11-16
    python3 docs/data/export_review_queue.py                  # every week with a main review sheet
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


def item(r: dict, week: str) -> dict:
    sev = _json(r.get("would_be_severity"), {})
    sources = [{"headline": s.get("headline", ""), "outlet": s.get("outlet", ""), "url": s.get("url", ""),
                "tier": s.get("source_tier", ""), "scope": s.get("content_scope", "")} for s in _json(r.get("sources"), [])]
    return {"id": r["proposed_event_id"], "week": week, "title": r["title"],
            "card_ids": [c for c in (r.get("card_ids") or "").split("|") if c],
            "S": int(r["would_be_S"]) if (r.get("would_be_S") or "").isdigit() else None,
            "severity": {k: v for k, v in sev.items()} if isinstance(sev, dict) else {},
            "tier": r.get("review_tier", ""), "certainty": r.get("certainty", ""), "reach": r.get("reach", ""),
            "reach_basis": r.get("reach_basis", ""), "announced": r.get("announced_date", ""), "effect": r.get("effect_date", ""),
            "confidence": r.get("confidence", ""), "flags": _json(r.get("validate_flags"), []),
            "evidence": _json(r.get("evidence_quotes"), []), "outlets": r.get("independent_outlets", ""),
            "sources": sources, "same_as_event_id": r.get("same_as_event_id", ""),
            "sheet_decision": r.get("decision", ""), "sheet_reviewer": r.get("reviewer", "")}


def sheet_path(week: str, review_dir: Path = REVIEW) -> Path:
    return review_dir / f"review_{week}.csv"


def sheet_weeks(review_dir: Path = REVIEW) -> list[str]:
    return sorted(m.group(1) for p in review_dir.glob("review_*.csv") if (m := re.fullmatch(r"review_(\d{4}-\d{2}-\d{2})\.csv", p.name)))


def build(week: str, review_dir: Path = REVIEW) -> dict:
    date.fromisoformat(week)
    path = sheet_path(week, review_dir)
    if not path.exists():
        raise SystemExit(f"No review sheet for the week of {week} ({path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}). "
                         f"Run the weekly news run for that week first (python -m validation.weekly_news_run --week {week}).")
    with path.open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r.get("review_tier") in TIERS]
    return {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "week": week,
            "sheet": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
            "tiers": list(TIERS), "items": [item(r, week) for r in rows]}


def write_index(out_dir: Path = OUT_DIR) -> list[str]:
    weeks = sorted((m.group(1) for p in out_dir.glob("review_queue_*.json")
                    if (m := re.fullmatch(r"review_queue_(\d{4}-\d{2}-\d{2})\.json", p.name))), reverse=True)
    (out_dir / "review_queue_index.json").write_text(json.dumps({"weeks": weeks}, indent=1) + "\n", encoding="utf-8")
    return weeks


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--week", action="append", help="Monday, YYYY-MM-DD (repeatable); default: every week with a main sheet")
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    ap.add_argument("--review-dir", type=Path, default=REVIEW)
    a = ap.parse_args(argv)
    for w in a.week or sheet_weeks(a.review_dir):
        data = build(w, a.review_dir)
        out = a.out_dir / f"review_queue_{w}.json"
        out.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        tiers = {t: sum(i["tier"] == t for i in data["items"]) for t in TIERS}
        print(f"{out}: {len(data['items'])} items {tiers}")
    print("weeks with a queue:", write_index(a.out_dir))


if __name__ == "__main__":
    main()
