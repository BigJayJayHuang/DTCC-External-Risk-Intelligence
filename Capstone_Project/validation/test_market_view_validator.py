"""validate_output.py rules for the prediction-market box (market_view) and shock_adjusted. Offline, standard library."""
import copy, importlib.util, json, unittest
from pathlib import Path

from .paths import PROJECT

REPO = PROJECT.parent
PUBLISHED = json.loads((REPO / "docs/data/risk_output.json").read_text())
_spec = importlib.util.spec_from_file_location("validate_output_mv", REPO / "docs/data/validate_output.py")
VO = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(VO)
_xspec = importlib.util.spec_from_file_location("export_risk_output_mv", REPO / "docs/data/export_risk_output.py")
EX = importlib.util.module_from_spec(_xspec); _xspec.loader.exec_module(EX)

ROW = {"question": "Will there be a government shutdown?", "p_yes": 0.68, "url": "https://kalshi.com/markets/kxgovshut"}
VIEW = {"ok": True, "topic": "government_shutdown", "match": "vetted", "as_of": "2026-11-09T05:00+00:00", "rows": [ROW],
        "question": ROW["question"], "p_yes": 0.68, "agreement": "agrees", "factor": 1.09, "applied": False}
EVENT = next(i for i in PUBLISHED["items"] if "event" in (i.get("S_source") or "") and i.get("shock") is not None)
MARKET = next(i for i in PUBLISHED["items"] if i.get("S_source") == "market" and i.get("shock") is not None)


def errs(it):
    return VO.market_errors(it)


class MarketViewValidator(unittest.TestCase):
    def test_published_file_has_only_watchlist_boxes_and_passes(self):
        self.assertFalse(any("shock_adjusted" in i for i in PUBLISHED["items"]))
        self.assertTrue(all(i["market_view"]["agreement"] == "analyst_mapped" for i in PUBLISHED["items"] if "market_view" in i))
        self.assertEqual([e for i in PUBLISHED["items"] for e in errs(i)], [])

    def test_export_output_passes_with_factor_off_and_on(self):
        off = EX.attach_market_view(copy.deepcopy(EVENT), VIEW)
        on = EX.attach_market_view(copy.deepcopy(EVENT), VIEW, apply_factor=True)
        mkt = EX.attach_market_view(copy.deepcopy(MARKET), VIEW, apply_factor=True)     # factor not applied: market-scored
        self.assertTrue(on["market_view"]["applied"])
        for it in (off, on, mkt):
            self.assertEqual(errs(it), [], it.get("id"))

    def test_shock_adjusted_rejected_when_factor_off(self):
        for it in (dict(EVENT, shock_adjusted=EVENT["shock"] + 0.5),                                  # no market_view
                   dict(EX.attach_market_view(copy.deepcopy(EVENT), VIEW), shock_adjusted=EVENT["shock"] * 1.09)):
            self.assertTrue(any("not applied" in e for e in errs(it)), errs(it))
        self.assertEqual(errs(dict(EVENT, shock_adjusted=EVENT["shock"])), [])                        # equal to shock: allowed

    def test_applied_factor_must_match_and_be_event_scored(self):
        on = EX.attach_market_view(copy.deepcopy(EVENT), VIEW, apply_factor=True)
        self.assertTrue(any("is not min(5" in e for e in errs(dict(on, shock_adjusted=on["shock_adjusted"] + 1))))
        forced = dict(MARKET, market_view=dict(VIEW, applied=True), shock_adjusted=round(min(5, MARKET["shock"] * 1.09), 1))
        self.assertTrue(any("does not come from an event" in e for e in errs(forced)))

    def test_market_view_shape(self):
        for bad, msg in ((dict(VIEW, factor=1.4), "factor must be"),
                         (dict(VIEW, match="auto", factor=1.09), "box only"),
                         (dict(VIEW, agreement="maybe"), "agreement"),
                         (dict(VIEW, rows=[ROW] * 4), "1 to 3"),
                         (dict(VIEW, rows=[dict(ROW, p_yes=1.2)]), "p_yes in [0, 1]"),
                         (dict(VIEW, rows=[dict(ROW, url="javascript:alert(1)")]), "http(s)"),
                         ("yes", "boolean ok")):
            self.assertTrue(any(msg in e for e in errs(dict(EVENT, market_view=bad))), (msg, errs(dict(EVENT, market_view=bad))))
        self.assertEqual(errs(dict(EVENT, market_view={"ok": False, "reason": "thin market at the snapshot"})), [])

    def test_validator_cli_rejects_shock_adjusted_without_factor(self):
        import subprocess, sys, tempfile
        data = copy.deepcopy(PUBLISHED)
        tgt = next(i for i in data["items"] if (i["id"], i["snapshot"]) == (EVENT["id"], EVENT["snapshot"]))
        tgt["shock_adjusted"] = tgt["shock"] + 1
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(data, f)
        res = subprocess.run([sys.executable, str(REPO / "docs/data/validate_output.py"), f.name], capture_output=True, text=True)
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn("market factor is not applied", res.stdout)
        Path(f.name).unlink()


if __name__ == "__main__":
    unittest.main()
