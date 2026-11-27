"""Kalshi watchlist (prediction_markets/watchlist.py, watchlist_todo.py): validation rules, the big-move rule, the full or
committed weekly file, and the to-do list. Offline, standard library only."""
import contextlib, csv, importlib.util, io, sys, tempfile, unittest
from pathlib import Path

from .paths import PROJECT

PM = PROJECT / "prediction_markets"


def module(name):
    sys.path.insert(0, str(PM))
    spec = importlib.util.spec_from_file_location(name, PM / f"{name}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


WL = module("watchlist")
TODO = module("watchlist_todo")
GOOD = {"market_ticker": "KXTEST-1", "risk_family": "Clearing and Settlement Financial Risks", "risk_subfamily": "Liquidity",
        "business_lines": "FICC|ECS", "related_card_ids": "FICC-GSD-02", "placement": "card", "why_it_matters": "x",
        "approved": "Y", "added_by": "Tester", "added_on": "2026-11-26"}


class Rules(unittest.TestCase):
    def test_committed_watchlist_is_valid(self):
        rows = WL.load()
        self.assertEqual(WL.errors(rows), [])
        self.assertEqual(len(rows), 10)
        self.assertTrue(all(r["approved"] == "Y" and r["added_by"] == "Wenqi Cai" and r["added_on"] in ("2026-11-26", "2026-11-27") for r in rows))
        fed = next(r for r in rows if r["market_ticker"] == "KXFEDDECISION-26DEC-H25")
        self.assertEqual((fed["related_card_ids"], fed["added_on"]), ("FICC-GSD-02", "2026-11-27"))
        self.assertEqual(len({r["market_ticker"] for r in rows}), len(rows))

    def test_each_rule(self):
        self.assertEqual(WL.errors([GOOD]), [])
        cases = [({"risk_family": "Market"}, "not one of the 12"),
                 ({"risk_subfamily": "AI adoption"}, "not allowed for Clearing"),
                 ({"risk_family": "Strategic", "risk_subfamily": "AI adoption", "placement": "horizon", "related_card_ids": ""}, None),
                 ({"risk_family": "Legal and Regulatory Compliance", "risk_subfamily": "Credit"}, "not allowed for Legal"),
                 ({"business_lines": "All"}, None),
                 ({"business_lines": "FICC|All"}, "must be All or"),
                 ({"business_lines": "Fixed Income"}, "must be All or"),
                 ({"business_lines": ""}, "must be All or"),
                 ({"related_card_ids": "FICC-GSD-99"}, "unknown related_card_ids"),
                 ({"placement": "sidebar"}, "placement 'sidebar'"),
                 ({"placement": "both", "related_card_ids": ""}, "needs at least one related card"),
                 ({"placement": "horizon", "related_card_ids": ""}, None),
                 ({"approved": "yes"}, "approved must be Y or blank"),
                 ({"approved": ""}, None),
                 ({"added_on": "26/11/2026"}, "not YYYY-MM-DD")]
        for change, msg in cases:
            errs = WL.errors([dict(GOOD, **change)])
            if msg is None:
                self.assertEqual(errs, [], change)
            else:
                self.assertTrue(any(msg in e for e in errs), (change, errs))
        self.assertTrue(any("listed twice" in e for e in WL.errors([GOOD, GOOD])))


class BigMove(unittest.TestCase):
    def test_rule(self):
        self.assertTrue(WL.big_move("0.40", "0.25", "15.0"))          # exactly 15 points
        self.assertTrue(WL.big_move("0.10", "0.30", "-20.0"))         # falling counts too (the size of the move)
        self.assertFalse(WL.big_move("0.40", "0.26", "14.0"))
        self.assertTrue(WL.big_move("0.52", "0.45", "7.0"))           # crossed 50% upward
        self.assertTrue(WL.big_move("0.48", "0.55", "-7.0"))          # crossed 50% downward
        self.assertTrue(WL.big_move("0.50", "0.49", "1.0"))           # 0.5 counts as above
        self.assertFalse(WL.big_move("0.70", "0.60", "10.0"))
        self.assertFalse(WL.big_move("0.40", "", ""))                 # no price 7 days before: never a big move
        self.assertTrue(WL.big_move("0.60", "0.40", ""))              # change computed when the column is blank


class Files(unittest.TestCase):
    def test_full_file_preferred_else_committed(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); (root / "2026-11-09").mkdir()
            self.assertIsNone(WL.candidates_path("2026-11-09", root))
            (root / "2026-11-09" / WL.COMMITTED).write_text("market_ticker\n")
            self.assertEqual(WL.candidates_path("2026-11-09", root).name, WL.COMMITTED)
            (root / "2026-11-09" / WL.FULL).write_text("market_ticker\n")
            self.assertEqual(WL.candidates_path("2026-11-09", root).name, WL.FULL)

    def test_committed_subset_keeps_liquid_and_watchlist_rows(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); (root / "w").mkdir()
            fields = ["market_ticker", "series_ticker", "liquidity_ok", "risk_family"]
            rows = [{"market_ticker": "A", "series_ticker": "S", "liquidity_ok": "Y", "risk_family": ""},
                    {"market_ticker": "B", "series_ticker": "S", "liquidity_ok": "N", "risk_family": ""},
                    {"market_ticker": "C", "series_ticker": "T", "liquidity_ok": "N", "risk_family": "Strategic"}]
            with (root / "w" / WL.FULL).open("w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
            out, kept, total = WL.write_committed("w", {"C"}, root)
            self.assertEqual((kept, total), (2, 3))
            self.assertEqual([r["market_ticker"] for r in WL.read_rows(out)], ["A", "C"])
            self.assertEqual(list(WL.read_rows(out)[0]), fields)                 # same columns, same order

    def test_committed_files_hold_every_watchlist_market(self):
        tickers = {r["market_ticker"] for r in WL.load()}
        for week in ("2026-11-02", "2026-11-09", "2026-11-16"):
            p = WL.KALSHI_DIR / week / WL.COMMITTED
            self.assertTrue(p.exists(), p)
            rows = WL.read_rows(p)
            present = {r["market_ticker"] for r in rows}
            expected = tickers - ({"KXJOINJENSENHUANG-27JAN-NVDA"} if week == "2026-11-02" else set())   # listed from Nov 9
            self.assertTrue(expected <= present, (week, expected - present))
            self.assertTrue(all(r["liquidity_ok"] == "Y" or r["market_ticker"] in tickers for r in rows))


class Todo(unittest.TestCase):
    def test_same_series_liquid_not_on_list(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); (root / "w").mkdir()
            fields = ["market_ticker", "series_ticker", "liquidity_ok", "event_title", "market_title", "prob_as_of",
                      "change_7d_pts", "open_interest", "close_time", "kalshi_url"]
            mk = lambda t, s, liq, oi="10": dict.fromkeys(fields, "") | {"market_ticker": t, "series_ticker": s, "liquidity_ok": liq, "open_interest": oi}
            with (root / "w" / WL.COMMITTED).open("w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
                w.writerows([mk("FED-A", "FED", "Y"), mk("FED-B", "FED", "Y", "50"), mk("FED-C", "FED", "N"),
                             mk("CPI-A", "CPI", "Y")])
            rows = TODO.todo("w", [{"market_ticker": "FED-A"}], root)
            self.assertEqual([(r["market_ticker"], r["watchlist_tickers"]) for r in rows], [("FED-B", "FED-A")])
            before = WL.WATCHLIST.read_bytes()
            with contextlib.redirect_stdout(io.StringIO()):
                TODO.main(["--week", "2026-11-16"])
            self.assertEqual(WL.WATCHLIST.read_bytes(), before)                    # never edits the watchlist


if __name__ == "__main__":
    unittest.main()
