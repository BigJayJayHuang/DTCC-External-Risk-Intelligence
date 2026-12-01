"""Apply the decisions exported from the review page (docs/review.html, "Export decisions") to a weekly review sheet.

    python -m validation.apply_review_decisions --decisions review_decisions_2026-11-09.json \
        --sheet data/events/review/review_2026-11-09.csv --dry-run
    python -m validation.apply_review_decisions --decisions review_decisions_2026-11-09.json \
        --sheet data/events/review/review_2026-11-09.csv

For each exported decision it writes, in the row with the same proposed_event_id:
- decision: reject, or approve when the reviewer kept the proposed cards, or edit when the cards were changed (then
  corrected_card_ids = the reviewer's cards);
- reviewer: the reviewer name recorded by the page (e.g. "Wenqi Cai"); reviewer_notes: the page's note.
Rows the reviewer marked "certainty or reach needs a change" are left untouched and listed: edit those in the CSV
(decision edit, corrected_certainty / corrected_reach) before running validation.promote_reviewed.

Refuses the whole file (nothing written) when a proposed_event_id is not in the sheet, a card id is not in the card
catalog, the decision is not approve / edit / reject, an approval has no card, the reviewer is empty, or the file's
week differs from the sheet's. A row that already has a decision is never overwritten unless --force; it is listed.
Prints a field-by-field diff. The sheet is rewritten atomically with the same CSV format; --dry-run writes nothing.
Next step (unchanged): python -m validation.promote_reviewed --sheet <sheet> --dry-run
"""
import argparse, csv, io, json, os, re, sys, tempfile
from pathlib import Path

from .llm_classifier import PROMPT_V14, prompt_parts_v13

PAGE_DECISIONS = {"approve": "approve", "approved": "approve", "edit": "edit", "reject": "reject", "denied": "reject", "deny": "reject"}
WRITTEN = ("decision", "reviewer", "corrected_card_ids", "reviewer_notes")


class DecisionError(Exception):
    pass


def split(v) -> list[str]:
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    return [x.strip() for x in str(v or "").split("|") if x.strip()]


def card_catalog() -> set[str]:
    _, _, catalog, _ = prompt_parts_v13(PROMPT_V14, "v1.4")
    return set(catalog)


def read_sheet(path: Path):
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text, newline="")))
    fields = list(csv.reader(io.StringIO(text, newline="")).__next__())
    return rows, fields, {"bom": raw.startswith(b"\xef\xbb\xbf"), "eol": "\r\n" if b"\r\n" in raw else "\n"}


def write_sheet(path: Path, rows, fields, fmt) -> None:
    out = io.StringIO(newline="")
    w = csv.DictWriter(out, fieldnames=fields, lineterminator=fmt["eol"])
    w.writeheader(); w.writerows(rows)
    data = out.getvalue().encode("utf-8")
    if fmt["bom"]:
        data = b"\xef\xbb\xbf" + data
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def sheet_week(path: Path) -> str | None:
    m = re.search(r"review_(\d{4}-\d{2}-\d{2})", path.name)
    return m.group(1) if m else None


def plan(decisions: list[dict], rows: list[dict], catalog: set[str], force=False, file_week=None, week=None):
    """(changes {pid: {field: new}}, kept_decided [pid], csv_edit [(pid, title, note)], problems [str])."""
    by_id = {r["proposed_event_id"]: r for r in rows}
    problems, changes, kept, csv_edit = [], {}, [], []
    if file_week and week and file_week != week:
        problems.append(f"decisions are for the week of {file_week}, the sheet is for {week}")
    seen = set()
    for n, d in enumerate(decisions):
        pid = str(d.get("proposed_event_id") or "").strip()
        tag = f"decision {n + 1} ({pid or 'no id'})"
        if pid not in by_id:
            problems.append(f"{tag}: proposed_event_id is not in the sheet"); continue
        if pid in seen:
            problems.append(f"{tag}: listed twice"); continue
        seen.add(pid)
        if d.get("week") and week and d["week"] != week:
            problems.append(f"{tag}: week {d['week']} is not the sheet's week {week}")
        kind = PAGE_DECISIONS.get(str(d.get("decision") or "").strip().lower())
        if kind is None:
            problems.append(f"{tag}: decision '{d.get('decision')}' is not approve, edit or reject"); continue
        reviewer = str(d.get("reviewer") or "").strip()
        if not reviewer:
            problems.append(f"{tag}: reviewer is empty")
        cards = split(d.get("corrected_card_ids") if "corrected_card_ids" in d else d.get("cards"))
        unknown = [c for c in cards if c not in catalog]
        if unknown:
            problems.append(f"{tag}: card ids not in the catalog: {unknown}")
        if kind != "reject" and not cards:
            problems.append(f"{tag}: an approval needs at least one card")
        row = by_id[pid]
        if d.get("needs_certainty_reach_edit"):
            csv_edit.append((pid, row.get("title", ""), str(d.get("reviewer_notes") or "").strip())); continue
        if (row.get("decision") or "").strip() and not force:
            kept.append(pid); continue
        proposed = split(row.get("card_ids"))
        if kind == "reject":
            new = {"decision": "reject", "corrected_card_ids": ""}
        elif kind == "edit" or sorted(cards) != sorted(proposed):
            new = {"decision": "edit", "corrected_card_ids": "|".join(cards)}
        else:
            new = {"decision": "approve", "corrected_card_ids": ""}
        new.update(reviewer=reviewer, reviewer_notes=str(d.get("reviewer_notes") or "").strip())
        changes[pid] = {k: v for k, v in new.items() if (row.get(k) or "") != v}
    return changes, kept, csv_edit, problems


def apply(decisions_path: Path, sheet: Path, dry_run=False, force=False, catalog=None, out=print) -> dict:
    payload = json.loads(Path(decisions_path).read_text(encoding="utf-8"))
    decisions = payload.get("decisions") if isinstance(payload, dict) else payload
    if not isinstance(decisions, list):
        raise DecisionError(f"{decisions_path}: no decisions list")
    rows, fields, fmt = read_sheet(Path(sheet))
    missing = [k for k in WRITTEN if k not in fields]
    if missing:
        raise DecisionError(f"{sheet}: missing columns {missing}")
    catalog = card_catalog() if catalog is None else catalog
    changes, kept, csv_edit, problems = plan(decisions, rows, catalog, force, payload.get("week") if isinstance(payload, dict) else None,
                                             sheet_week(Path(sheet)))
    if problems:
        raise DecisionError("Decisions refused; nothing written:\n  " + "\n  ".join(problems))
    out(f"{'DRY RUN: ' if dry_run else ''}{sheet}: {len(decisions)} decision(s) in {decisions_path}")
    for pid, ch in changes.items():
        row = next(r for r in rows if r["proposed_event_id"] == pid)
        if not ch:
            out(f"  = {pid}: already as decided"); continue
        out(f"  ~ {pid} ({row.get('review_tier')}): {row.get('title', '')[:70]}")
        for k, v in ch.items():
            out(f"      {k}: {row.get(k) or ''!r} -> {v!r}")
    for pid in kept:
        out(f"  ! {pid}: already has a decision in the sheet; not overwritten (use --force)")
    if csv_edit:
        out("Edit these rows in the CSV yourself (certainty or reach needs a change; decision edit, corrected_certainty / corrected_reach):")
        for pid, title, note in csv_edit:
            out(f"  - {pid}: {title[:70]}{f' — note: {note}' if note else ''}")
    for r in rows:                                      # apply in memory (also for the summary below)
        r.update(changes.get(r["proposed_event_id"], {}))
    open_rows = [r["proposed_event_id"] for r in rows if r.get("review_tier") in ("required", "date_review") and not (r.get("decision") or "").strip()]
    if open_rows:
        out(f"Still without a decision (required / date_review): {', '.join(open_rows)}")
    written = sum(1 for c in changes.values() if c)
    if not dry_run and written:
        write_sheet(Path(sheet), rows, fields, fmt)
    out(f"{'Would change' if dry_run else 'Changed'} {written} row(s). Next: python -m validation.promote_reviewed --sheet {sheet} --dry-run")
    return {"changes": changes, "kept_decided": kept, "csv_edit": [p for p, _, _ in csv_edit], "undecided": open_rows, "written": 0 if dry_run else written}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--decisions", type=Path, required=True, help="review_decisions_<week>.json from the review page")
    ap.add_argument("--sheet", type=Path, required=True, help="data/events/review/review_<week>.csv")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="overwrite rows that already have a decision")
    a = ap.parse_args(argv)
    try:
        apply(a.decisions, a.sheet, a.dry_run, a.force)
    except DecisionError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
