"""Export of the horizon tables (docs/data/export_risk_output.py): market_odds from the watchlist, card boxes, scheduled
items dated from each week's as-of date, DTCC-wide ("All") cards, and the validator rules for them. Offline."""
import copy, csv, importlib.util, json, tempfile, unittest
from datetime import date
from pathlib import Path

from . import scoring_v1_3 as S13
from .paths import PROJECT

REPO = PROJECT.parent


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


EX = module(REPO / "docs/data/export_risk_output.py", "export_risk_output_hz")
VO = module(REPO / "docs/data/validate_output.py", "validate_output_hz")
DATA = EX.build(EX.WEEKS)
PUBLISHED = json.loads((REPO / "docs/data/risk_output.json").read_text())
SCORE_KEYS = ("shock", "vulnerability", "status", "show_on_main", "S_source", "V_tier")


def errors(data):
    snaps = {s["id"] for s in data["snapshots"]}
    return VO.horizon_errors(data, snaps)


class Scores(unittest.TestCase):
    def test_scores_unchanged_and_tables_added(self):
        before = {(i["id"], i["snapshot"]): tuple(i.get(k) for k in SCORE_KEYS) for i in PUBLISHED["items"]}
        after = {(i["id"], i["snapshot"]): tuple(i.get(k) for k in SCORE_KEYS) for i in DATA["items"]}
        self.assertEqual(before, after)
        self.assertEqual([i["id"] for i in PUBLISHED["items"]], [i["id"] for i in DATA["items"]])     # same order
        self.assertEqual(DATA["lines"], PUBLISHED["lines"])
        self.assertFalse(any("shock_adjusted" in i for i in DATA["items"]))                         # factor off by default
        self.assertEqual(errors(DATA), [])


class MarketOdds(unittest.TestCase):
    def test_only_weeks_with_their_own_file(self):
        weeks = {r["snapshot"] for r in DATA["market_odds"]}
        self.assertEqual(weeks, {"2026-11-02", "2026-11-09", "2026-11-16", "2026-11-23"})   # Oct 19 / Oct 26 have no Kalshi file: no odds, never borrowed
        sunday_close = {"2026-11-02": "2026-11-09T05:00", "2026-11-09": "2026-11-16T05:00", "2026-11-16": "2026-11-23T05:00",
                        "2026-11-23": "2026-11-30T05:00"}
        self.assertTrue(all(r["as_of_utc"].startswith(sunday_close[r["snapshot"]]) for r in DATA["market_odds"]))   # each week's own prices
        self.assertEqual({w["snapshot"]: w["kalshi_as_of_utc"] for w in DATA["week_as_of"]},
                         {"2026-11-23": "2026-11-30T05:00Z", "2026-11-16": "2026-11-23T05:00Z", "2026-11-09": "2026-11-16T05:00Z",
                          "2026-11-02": "2026-11-09T05:00Z", "2026-10-26": None, "2026-10-19": None})

    def test_settled_market_has_no_row_after_it_closed(self):
        """KXJOINJENSENHUANG closed on Nov 23 (settled YES): it is not in the Nov 23 snapshot (as of the Nov 29 close), so that
        week has no row and the card box shows only its other watchlist market; earlier weeks keep their own prices."""
        huang = "KXJOINJENSENHUANG-27JAN-NVDA"
        self.assertEqual({r["snapshot"]: r["prob_as_of"] for r in DATA["market_odds"] if r["market_ticker"] == huang},
                         {"2026-11-09": 0.23, "2026-11-16": 0.1})
        self.assertEqual(sum(r["snapshot"] == "2026-11-23" for r in DATA["market_odds"]), 9)
        box = next(i for i in DATA["items"] if i["card_id"] == "ECS-NSCC-LIQ" and i["snapshot"] == "2026-11-23")["market_view"]
        self.assertEqual([r["market_ticker"] for r in box["rows"]], ["KXINXMAXY-01JAN2027-7999.99"])

    def test_row_fields_and_big_move(self):
        rows, _ = EX.market_odds_table(["2026-11-02", "2026-11-09", "2026-11-16"])
        need = {"market_ticker", "event_title", "market_title", "prob_as_of", "prob_7d_before", "change_7d_pts", "close_time",
                "kalshi_url", "as_of_utc", "result", "settled_at", "risk_family", "risk_subfamily", "business_lines",
                "related_card_ids", "placement", "why_it_matters", "approved", "added_by", "added_on", "big_move"}
        self.assertTrue(all(need <= set(r) for r in rows))
        self.assertEqual({w: sum(r["snapshot"] == w for r in rows) for w in ("2026-11-02", "2026-11-09", "2026-11-16")},
                         {"2026-11-02": 9, "2026-11-09": 10, "2026-11-16": 10})
        for r in rows:
            ch = r["change_7d_pts"]
            want = (ch is not None and abs(ch) >= 15) or (r["prob_7d_before"] is not None and (r["prob_as_of"] >= .5) != (r["prob_7d_before"] >= .5))
            self.assertEqual(r["big_move"], want, r)
        big = {r["market_ticker"] for r in rows if r["snapshot"] == "2026-11-02" and r["big_move"]}
        self.assertEqual(big, {"KXINXMAXY-01JAN2027-7999.99", "KXNOTE10Y-26DEC31-T4.99"})

    def test_drafts_only_on_request(self):
        with tempfile.TemporaryDirectory() as d:
            wl = Path(d) / "kalshi_watchlist.csv"
            rows = list(csv.DictReader(EX.WLM.WATCHLIST.open(encoding="utf-8")))
            rows[0]["approved"] = ""
            with wl.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
            plain, _ = EX.market_odds_table(["2026-11-02"], watchlist_path=wl)
            drafts, _ = EX.market_odds_table(["2026-11-02"], drafts=True, watchlist_path=wl)
            t = rows[0]["market_ticker"]
            self.assertNotIn(t, {r["market_ticker"] for r in plain})
            self.assertEqual([r["draft"] for r in drafts if r["market_ticker"] == t], [True])

    def test_reduced_file_gives_the_same_odds(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "2026-11-02").mkdir()
            src = EX.WLM.KALSHI_DIR / "2026-11-02" / EX.WLM.COMMITTED
            (Path(d) / "2026-11-02" / EX.WLM.COMMITTED).write_bytes(src.read_bytes())
            reduced, _ = EX.market_odds_table(["2026-11-02"], root=Path(d))
        full, _ = EX.market_odds_table(["2026-11-02"])
        self.assertEqual(reduced, full)

    def test_invalid_watchlist_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            wl = Path(d) / "w.csv"
            wl.write_text(EX.WLM.WATCHLIST.read_text().replace(",both,", ",sidebar,", 1))
            with self.assertRaises(ValueError):
                EX.market_odds_table(["2026-11-02"], watchlist_path=wl)


class CardBoxes(unittest.TestCase):
    def test_nov2_boxes_from_the_watchlist(self):
        boxes = {(i["snapshot"], i["id"]): i["market_view"] for i in DATA["items"] if "market_view" in i and i["snapshot"] == "2026-11-02"}
        self.assertEqual(sorted(boxes), [("2026-11-02", "ecs-nscc-liq"), ("2026-11-02", "ficc-gsd-01"),
                                         ("2026-11-02", "ficc-gsd-02"), ("2026-11-02", "ficc-mbsd-01")])
        for v in boxes.values():
            self.assertEqual((v["agreement"], v["factor"], v["applied"], v["match"]), ("analyst_mapped", 1.0, False, "analyst"))
            self.assertLessEqual(len(v["rows"]), 3)
            self.assertNotIn("result", v["rows"][0])                 # outcomes never reach the card
        self.assertEqual([r["market_ticker"] for r in boxes[("2026-11-02", "ficc-gsd-01")]["rows"]],
                         ["KXRATEHIKE-2026-2", "KXNOTE10Y-26DEC31-T4.99"])           # the Fed market is on FICC-GSD-02 only
        self.assertEqual([r["market_ticker"] for r in boxes[("2026-11-02", "ficc-gsd-02")]["rows"]], ["KXFEDDECISION-26DEC-H25"])
        self.assertEqual([e for i in DATA["items"] if "market_view" in i for e in VO.market_errors(i)], [])   # every week's boxes are valid

    def test_open_interest_order_and_jensen_huang_on_ecs_liquidity(self):
        rows, _ = EX.market_odds_table(["2026-11-02", "2026-11-09", "2026-11-16"])
        views = EX.watchlist_views(rows)
        for w in ("2026-11-09", "2026-11-16"):
            box = views[(w, "ECS-NSCC-LIQ")]
            self.assertIn("KXJOINJENSENHUANG-27JAN-NVDA", [r["market_ticker"] for r in box["rows"]])
        self.assertNotIn("KXJOINJENSENHUANG-27JAN-NVDA", [r["market_ticker"] for r in views[("2026-11-02", "ECS-NSCC-LIQ")]["rows"]])
        oi = {r["market_ticker"]: r["open_interest"] or 0 for r in rows if r["snapshot"] == "2026-11-02"}
        gsd01 = [r["market_ticker"] for r in views[("2026-11-02", "FICC-GSD-01")]["rows"]]
        self.assertEqual(gsd01, sorted(gsd01, key=lambda t: -oi[t]))
        horizon_only = {r["market_ticker"] for r in rows if r["placement"] == "horizon"}
        self.assertFalse(horizon_only & {r["market_ticker"] for v in views.values() for r in v["rows"]})

    def test_watchlist_rows_first_then_classifier_max_3_deduplicated(self):
        mapped = {"ok": True, "agreement": "analyst_mapped", "factor": 1.0, "applied": False,
                  "rows": [{"question": "Fed", "market_ticker": "KXFED-H25", "markets": ["KXFED-H25"], "p_yes": 0.77}]}
        clf = {"ok": True, "agreement": "agrees", "factor": 1.09, "applied": False, "topic": "fed_cut",
               "rows": [{"question": "Fed (classifier)", "event_ticker": "KXFED", "markets": ["KXFED-H25"], "p_yes": 0.77},
                        {"question": "A", "markets": ["KXA-1"], "p_yes": 0.1}, {"question": "B", "markets": ["KXB-1"], "p_yes": 0.2},
                        {"question": "C", "markets": ["KXC-1"], "p_yes": 0.3}]}
        out = EX.merge_views(clf, mapped)
        self.assertEqual([r["question"] for r in out["rows"]], ["Fed", "A", "B"])          # duplicate KXFED-H25 dropped, max 3
        self.assertEqual((out["analyst_rows"], out["agreement"], out["factor"], out["question"]), (1, "agrees", 1.09, "Fed"))
        self.assertIs(EX.merge_views(None, mapped), mapped)
        self.assertIs(EX.merge_views(clf, None), clf)
        self.assertEqual(VO.market_errors({"shock": 3, "S_source": "market", "market_view": out}), [])
        self.assertTrue(VO.market_errors({"shock": 3, "market_view": dict(out, analyst_rows=5)}))

    def test_merged_box_in_the_export(self):
        clf = {"ok": True, "topic": "fed_cut", "match": "vetted", "as_of": "2026-11-09T05:00+00:00", "agreement": "agrees",
               "factor": 1.09, "applied": False, "question": "Will the Fed cut in December?", "p_yes": 0.3, "p_no": 0.7,
               "rows": [{"question": "Will the Fed cut in December?", "event_ticker": "KXFEDDECISION-26DEC",
                         "markets": ["KXFEDDECISION-26DEC-C25"], "p_yes": 0.3, "p_no": 0.7}]}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "market_views_2026-11-02.json").write_text(json.dumps({"cards": {"FICC-GSD-02": clf}}))
            out = EX.build(EX.WEEKS, market_views_dir=Path(d))
        box = next(i["market_view"] for i in out["items"] if (i["id"], i["snapshot"]) == ("ficc-gsd-02", "2026-11-02"))
        self.assertEqual([r.get("market_ticker") or r["markets"][0] for r in box["rows"]],
                         ["KXFEDDECISION-26DEC-H25", "KXFEDDECISION-26DEC-C25"])                 # watchlist row, then classifier row
        self.assertEqual((box["analyst_rows"], box["agreement"]), (1, "agrees"))
        self.assertFalse(any("shock_adjusted" in i for i in out["items"]))
        self.assertEqual([e for i in out["items"] for e in VO.market_errors(i)], [])

    def test_analyst_mapped_box_never_scales(self):
        it = next(i for i in DATA["items"] if i.get("market_view"))
        bad = dict(it, market_view=dict(it["market_view"], factor=1.1))
        self.assertTrue(any("box only" in e for e in VO.market_errors(bad)))
        x = EX.attach_market_view({"shock": 3, "S_source": "event_manual"}, it["market_view"], apply_factor=True)
        self.assertNotIn("shock_adjusted", x)


class Scheduled(unittest.TestCase):
    def test_days_left_from_the_week_as_of_date(self):
        rows = [s for s in DATA["scheduled"] if s["snapshot"] == "2026-11-02"]
        self.assertTrue(all(s["as_of"] == "2026-11-08" for s in rows))                # the week's Sunday
        self.assertEqual({s["title"]: s["days_left"] for s in rows}["Triple witching"], (date(2026, 12, 18) - date(2026, 11, 8)).days)
        self.assertEqual([s["date"] for s in rows], sorted(s["date"] for s in rows))

    def test_past_items_dropped_and_far_items_flagged(self):
        sched = [{"date": "2026-11-01", "title": "past", "business_lines": ["FICC"], "risk_family": "Strategic", "risk_subfamily": None, "related_card_ids": []},
                 {"date": "2026-11-08", "title": "as-of day", "business_lines": ["FICC"], "risk_family": "Strategic", "risk_subfamily": None, "related_card_ids": []},
                 {"date": "2027-11-08", "title": "12 months", "business_lines": ["All"], "risk_family": "Strategic", "risk_subfamily": None, "related_card_ids": []},
                 {"date": "2027-11-09", "title": "13 months", "business_lines": ["All"], "risk_family": "Strategic", "risk_subfamily": None, "related_card_ids": []}]
        out = {s["title"]: s for s in EX.scheduled_table(sched, ["2026-11-02"])}
        self.assertNotIn("past", out)
        self.assertEqual((out["as-of day"]["days_left"], out["12 months"]["beyond_12m"], out["13 months"]["beyond_12m"]), (0, False, True))
        self.assertEqual(EX.coming_by_line(sched), {"FICC": [{"date": "2026-11-01", "title": "past"}, {"date": "2026-11-08", "title": "as-of day"}]})

    def test_validator_rejects_wrong_dating(self):
        for change, msg in (({"days_left": 1}, "days_left must be"), ({"beyond_12m": True}, "beyond_12m must be"),
                            ({"date": "2026-10-01", "days_left": -24}, "dated before")):
            data = copy.deepcopy(DATA)
            data["scheduled"][0].update(change)
            self.assertTrue(any(msg in e for e in errors(data)), (change, errors(data)))

    def test_bad_config_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "s.csv"
            p.write_text("date,title,business_lines,risk_family,risk_subfamily,related_card_ids\n2026-12-01,x,Fixed income,Strategic,,\n")
            with self.assertRaises(ValueError):
                EX.load_scheduled(p)


class AllLineCards(unittest.TestCase):
    def test_all_line_card_is_valid_and_gets_no_tab(self):
        it = copy.deepcopy(next(i for i in PUBLISHED["items"] if i["snapshot"] == "2026-11-02" and i["status"] == "scored"))
        it = {k: v for k, v in it.items() if not k.startswith("front_")}     # no reviewed card front for a test card
        it.update(business_line="All", card_id=None, id="dtcc-wide-test")
        data = copy.deepcopy(PUBLISHED); data["items"].append(it)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(data, f)
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(VO.main(f.name), 0)
        Path(f.name).unlink()
        bad = dict(it, business_line="Enterprise")
        data["items"][-1] = bad
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(data, f)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(VO.main(f.name), 1)
        self.assertIn("not one of the 10 lines or All", out.getvalue())
        Path(f.name).unlink()

    def test_card_lines_accepts_all(self):
        table = {"EW-TEST": [{"card_id": "EW-TEST", "business_line": "All", "id_suffix": "", "risk_family": "Strategic", "risk_subfamily": "AI adoption"}]}
        self.assertEqual(S13.check_line_table(table, ["EW-TEST"]), [])
        table["EW-TEST"][0]["business_line"] = "Enterprise"
        self.assertTrue(S13.check_line_table(table, ["EW-TEST"]))

    def test_all_line_scheduled_item_has_no_tab(self):
        self.assertEqual(EX.coming_by_line([{"date": "2027-01-01", "title": "x", "business_lines": ["All"]}]), {})


if __name__ == "__main__":
    unittest.main()
