"""docs/data/export_review_queue.py: main and supplementary (part N) sheets, file names, labels and the week index, and that
decisions exported from a part-2 queue (top-level week = the Monday) pass the importer's week check. Offline."""
import contextlib, csv, importlib.util, io, json, tempfile, unittest
from pathlib import Path

from .paths import PROJECT
from . import apply_review_decisions as ARD

_spec = importlib.util.spec_from_file_location("export_review_queue", PROJECT.parent / "docs" / "data" / "export_review_queue.py")
RQ = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(RQ)

FIELDS = ["proposed_event_id", "title", "card_ids", "would_be_S", "would_be_severity", "review_tier", "certainty", "reach",
          "reach_basis", "announced_date", "effect_date", "confidence", "validate_flags", "evidence_quotes", "independent_outlets",
          "sources", "same_as_event_id", "decision", "reviewer"]


def sheet(path: Path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})


class PartQueues(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.review, self.out = d / "review", d / "out"
        self.review.mkdir(); self.out.mkdir()
        sheet(self.review / "review_2026-11-23.csv", [{"proposed_event_id": "PE-1", "title": "Part one item", "review_tier": "required"}])
        sheet(self.review / "review_2026-11-23_part2.csv", [
            {"proposed_event_id": "PE-2", "title": "Part two item", "review_tier": "required", "card_ids": "ECS-DTC-01"},
            {"proposed_event_id": "PE-3", "title": "Context", "review_tier": "context"}])
        sheet(self.review / "review_2026-11-23_run_20261130T000000Z.csv", [{"proposed_event_id": "PE-9", "title": "x", "review_tier": "required"}])
        sheet(self.review / "review_2026-11-16.csv", [{"proposed_event_id": "PE-4", "title": "Earlier", "review_tier": "auto"}])

    def tearDown(self):
        self.tmp.cleanup()

    def run_main(self, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            RQ.main(["--out-dir", str(self.out), "--review-dir", str(self.review), *args])

    def test_part_sheet_file_label_and_items(self):
        main_before = None
        self.run_main("--week", "2026-11-23")
        main_before = (self.out / "review_queue_2026-11-23.json").read_text()
        self.run_main("--week", "2026-11-23", "--part", "2")
        q = json.loads((self.out / "review_queue_2026-11-23_part2.json").read_text())
        self.assertEqual((q["week"], q["part"], q["queue"], q["label"]), ("2026-11-23", 2, "2026-11-23_part2", "Week of 2026-11-23 · part 2"))
        self.assertTrue(q["sheet"].endswith("review_2026-11-23_part2.csv"))
        self.assertEqual([i["id"] for i in q["items"]], ["PE-2"])                      # context rows are not reviewed here
        self.assertEqual((q["items"][0]["week"], q["items"][0]["queue"]), ("2026-11-23", "2026-11-23_part2"))
        self.assertEqual((self.out / "review_queue_2026-11-23.json").read_text(), main_before)   # main queue untouched
        ix = json.loads((self.out / "review_queue_index.json").read_text())
        self.assertEqual(ix["weeks"], ["2026-11-23_part2", "2026-11-23"])
        self.assertEqual(ix["labels"], {"2026-11-23_part2": "Week of 2026-11-23 · part 2", "2026-11-23": "Week of 2026-11-23"})

    def test_default_run_finds_main_and_part_sheets_only(self):
        self.run_main()
        names = sorted(p.name for p in self.out.glob("review_queue_2026-*.json"))
        self.assertEqual(names, ["review_queue_2026-11-16.json", "review_queue_2026-11-23.json", "review_queue_2026-11-23_part2.json"])
        self.assertEqual(RQ.sheet_weeks(self.review), [("2026-11-16", None), ("2026-11-23", None), ("2026-11-23", 2)])

    def test_part_rules(self):
        with self.assertRaises(SystemExit):
            RQ.build("2026-11-23", self.review, 1)
        with self.assertRaises(SystemExit):
            RQ.build("2026-11-23", self.review, 3)                                     # no review_2026-11-23_part3.csv

    def test_page_decisions_from_part_queue_pass_the_week_check(self):
        """The page exports week = the Monday (queue = 2026-11-23_part2); the sheet's week comes from its file name."""
        rows = [{"proposed_event_id": "PE-2", "title": "Part two item", "review_tier": "required"}]
        payload_week = "2026-11-23"
        self.assertEqual(ARD.sheet_week(self.review / "review_2026-11-23_part2.csv"), payload_week)
        decision = {"proposed_event_id": "PE-2", "week": "2026-11-23", "decision": "rejected", "reviewer": "Tester"}
        _, _, _, problems = ARD.plan([decision], rows, set(), False, payload_week, ARD.sheet_week(self.review / "review_2026-11-23_part2.csv"))
        self.assertFalse([p for p in problems if "week" in p], problems)
        _, _, _, problems = ARD.plan([decision], rows, set(), False, "2026-11-23_part2", "2026-11-23")
        self.assertTrue(any("week" in p for p in problems))                            # why the page must not send the queue key


if __name__ == "__main__":
    unittest.main()
