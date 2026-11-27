"""validation/apply_review_decisions.py (review page decisions -> review sheet) and docs/data/export_review_queue.py.
Runs on temporary copies of the week of 2026-11-02 sheet. Offline; no AWS."""
import contextlib, csv, importlib.util, io, json, shutil, tempfile, unittest
from pathlib import Path

from . import apply_review_decisions as A
from . import promote_reviewed as P
from .paths import PROJECT

SHEET = PROJECT / "data/events/review/review_2026-11-02.csv"
ROWS = list(csv.DictReader(io.StringIO(SHEET.read_text(encoding="utf-8"), newline="")))
CATALOG = A.card_catalog()
_spec = importlib.util.spec_from_file_location("export_review_queue", PROJECT.parent / "docs/data/export_review_queue.py")
Q = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(Q)


def first(pred):
    return next(r for r in ROWS if pred(r))


REQ = first(lambda r: r["review_tier"] == "required")
AUTO = first(lambda r: r["review_tier"] == "auto")
OTHER = next(r for r in ROWS if r["review_tier"] == "required" and r["proposed_event_id"] != REQ["proposed_event_id"])


def dec(row, decision="approve", cards=None, reviewer="Wenqi Cai", note="", **extra):
    return {"proposed_event_id": row["proposed_event_id"], "week": "2026-11-02", "title": row["title"], "decision": decision,
            "corrected_card_ids": "|".join(cards if cards is not None else row["card_ids"].split("|")), "reviewer": reviewer,
            "reviewer_notes": note, "decided_at": "2026-11-27T10:00:00Z", **extra}


class Importer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); d = Path(self.tmp.name)
        self.sheet = d / "review_2026-11-02.csv"; shutil.copy(SHEET, self.sheet)
        self.file = d / "review_decisions_2026-11-02.json"

    def tearDown(self):
        self.tmp.cleanup()

    def run_apply(self, decisions, week="2026-11-02", **kw):
        self.file.write_text(json.dumps({"exported_at": "2026-11-27T10:00:00Z", "exported_by": "admin", "week": week,
                                         "decisions": decisions}))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            res = A.apply(self.file, self.sheet, catalog=CATALOG, out=print, **kw)
        return res, out.getvalue()

    def rows(self):
        return {r["proposed_event_id"]: r for r in csv.DictReader(io.StringIO(self.sheet.read_text(encoding="utf-8"), newline=""))}

    def test_dry_run_prints_diff_and_writes_nothing(self):
        before = self.sheet.read_bytes()
        res, out = self.run_apply([dec(REQ, note="checked")], dry_run=True)
        self.assertEqual(self.sheet.read_bytes(), before)
        self.assertIn("DRY RUN", out)
        self.assertIn(f"~ {REQ['proposed_event_id']}", out)
        self.assertIn("decision: '' -> 'approve'", out)
        self.assertIn("reviewer: '' -> 'Wenqi Cai'", out)
        self.assertEqual(res["written"], 0)

    def test_approve_edit_reject_and_only_those_cells_change(self):
        new_cards = ["FICC-GSD-02"] if "FICC-GSD-02" not in REQ["card_ids"] else ["ECS-NSCC-LIQ"]
        res, out = self.run_apply([dec(REQ, note="looks right"), dec(OTHER, cards=new_cards, note="wrong card"),
                                   dec(AUTO, decision="denied")])
        r = self.rows()
        self.assertEqual((r[REQ["proposed_event_id"]]["decision"], r[REQ["proposed_event_id"]]["corrected_card_ids"],
                          r[REQ["proposed_event_id"]]["reviewer"], r[REQ["proposed_event_id"]]["reviewer_notes"]),
                         ("approve", "", "Wenqi Cai", "looks right"))
        self.assertEqual((r[OTHER["proposed_event_id"]]["decision"], r[OTHER["proposed_event_id"]]["corrected_card_ids"]),
                         ("edit", "|".join(new_cards)))                         # cards changed -> edit
        self.assertEqual(r[AUTO["proposed_event_id"]]["decision"], "reject")
        changed = {REQ["proposed_event_id"], OTHER["proposed_event_id"], AUTO["proposed_event_id"]}
        for pid, row in r.items():                                             # nothing else touched
            orig = next(x for x in ROWS if x["proposed_event_id"] == pid)
            diff = {k for k in row if row[k] != orig[k]}
            self.assertTrue(diff <= set(A.WRITTEN) if pid in changed else not diff, (pid, diff))
        self.assertIn("Still without a decision", out)
        P.check_sheet([x for x in r.values() if x["proposed_event_id"] in changed], CATALOG)   # promote_reviewed accepts the rows

    def test_same_cards_in_another_order_is_approve(self):
        cards = REQ["card_ids"].split("|")[::-1]
        self.run_apply([dec(REQ, cards=cards)])
        self.assertEqual(self.rows()[REQ["proposed_event_id"]]["decision"], "approve")

    def test_refusals_write_nothing(self):
        before = self.sheet.read_bytes()
        cases = [([dict(dec(REQ), proposed_event_id="PE-2026-11-02-nope")], "not in the sheet"),
                 ([dec(REQ, cards=["FICC-GSD-99"])], "not in the catalog"),
                 ([dec(REQ, reviewer=" ")], "reviewer is empty"),
                 ([dec(REQ, decision="maybe")], "is not approve, edit or reject"),
                 ([dec(REQ, cards=[])], "needs at least one card"),
                 ([dec(REQ), dec(REQ)], "listed twice")]
        for decisions, msg in cases:
            with self.assertRaises(A.DecisionError) as e:
                self.run_apply(decisions)
            self.assertIn(msg, str(e.exception))
            self.assertEqual(self.sheet.read_bytes(), before)
        with self.assertRaises(A.DecisionError) as e:
            self.run_apply([dec(REQ)], week="2026-11-09")
        self.assertIn("the sheet is for 2026-11-02", str(e.exception))

    def test_existing_decision_kept_unless_force(self):
        self.run_apply([dec(REQ, decision="reject", reviewer="First Reviewer")])
        res, out = self.run_apply([dec(REQ, reviewer="Wenqi Cai")])
        self.assertEqual((self.rows()[REQ["proposed_event_id"]]["decision"], self.rows()[REQ["proposed_event_id"]]["reviewer"]),
                         ("reject", "First Reviewer"))
        self.assertIn("not overwritten", out)
        self.assertEqual(res["kept_decided"], [REQ["proposed_event_id"]])
        self.run_apply([dec(REQ, reviewer="Wenqi Cai")], force=True)
        self.assertEqual(self.rows()[REQ["proposed_event_id"]]["decision"], "approve")

    def test_certainty_or_reach_rows_left_for_csv_edit(self):
        res, out = self.run_apply([dec(REQ, note="reach should be 1", needs_certainty_reach_edit=True), dec(AUTO)])
        self.assertEqual(self.rows()[REQ["proposed_event_id"]]["decision"], "")
        self.assertEqual(res["csv_edit"], [REQ["proposed_event_id"]])
        self.assertIn("Edit these rows in the CSV yourself", out)
        self.assertIn("reach should be 1", out)

    def test_cli_exit_codes(self):
        self.file.write_text(json.dumps({"week": "2026-11-02", "decisions": [dict(dec(REQ), proposed_event_id="nope")]}))
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(A.main(["--decisions", str(self.file), "--sheet", str(self.sheet)]), 1)
        self.file.write_text(json.dumps({"week": "2026-11-02", "decisions": [dec(REQ)]}))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(A.main(["--decisions", str(self.file), "--sheet", str(self.sheet), "--dry-run"]), 0)


class Queue(unittest.TestCase):
    def test_weekly_queue_tiers_fields_and_index(self):
        data = Q.build("2026-11-02")
        self.assertEqual({i["tier"] for i in data["items"]} - set(Q.TIERS), set())
        self.assertEqual(len(data["items"]), sum(r["review_tier"] in Q.TIERS for r in ROWS))
        it = data["items"][0]
        for k in ("tier", "S", "severity", "card_ids", "outlets", "sources", "evidence", "certainty", "reach"):
            self.assertIn(k, it)
        with tempfile.TemporaryDirectory() as d:
            for w in ("2026-11-02", "2026-11-09"):
                (Path(d) / f"review_queue_{w}.json").write_text("{}")
            self.assertEqual(Q.write_index(Path(d)), ["2026-11-09", "2026-11-02"])

    def test_missing_week_says_how_to_make_it(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit) as e:
                Q.build("2026-11-09", Path(d))
        self.assertIn("weekly_news_run", str(e.exception))


if __name__ == "__main__":
    unittest.main()
