"""DTCC risk families (display only): card_lines.csv and risk_families.csv, the export's family fields and tables, and the
validator rules. Standard library only; no AWS, no model."""
import csv, copy, importlib.util, json, subprocess, sys, tempfile, unittest
from pathlib import Path

from . import scoring_v1_3 as S13
from .paths import PROJECT

REPO = PROJECT.parent
CONFIG = PROJECT / "results/scoring/v1.3_indicator/config"
PUBLISHED = json.loads((REPO / "docs/data/risk_output.json").read_text())
CSFR = "Clearing and Settlement Financial Risks"


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


EX = module(REPO / "docs/data/export_risk_output.py", "export_risk_output_fam")


def rows(name):
    with (CONFIG / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def validate(data):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(data, f)
    return subprocess.run([sys.executable, str(REPO / "docs/data/validate_output.py"), f.name], capture_output=True, text=True)


class Config(unittest.TestCase):
    def test_card_lines_use_the_taxonomy_and_keep_the_legacy_label(self):
        legacy = {"Market": (CSFR, "Margin and Collateral"), "Liquidity": (CSFR, "Liquidity"), "Credit": (CSFR, "Credit"),
                  "Regulatory": ("Legal and Regulatory Compliance", ""), "Cyber": ("Cybersecurity and Information Protection", "")}
        for r in rows("card_lines.csv"):
            self.assertIn(r["risk_family"], EX.FAMILY_NAMES, r)
            if r["risk_category_legacy"] == "Operational":
                self.assertIn((r["risk_family"], r["risk_subfamily"]), [("Business Continuity", ""), ("Processing and Operations", "")])
            else:
                self.assertEqual((r["risk_family"], r["risk_subfamily"]), legacy[r["risk_category_legacy"]], r)
        self.assertEqual({r["risk_family"] for r in rows("card_lines.csv") if r["card_id"] == "XE-DISRUPT"}, {"Business Continuity"})

    def test_coverage_follows_the_cards(self):
        fams = EX.load_risk_families()
        self.assertEqual([f["family"] for f in fams], EX.FAMILY_NAMES)                    # display order = DTCC's list
        with_cards = {r["risk_family"] for r in rows("card_lines.csv")}
        cov = {f["family"]: f["coverage"] for f in fams}
        self.assertEqual({f for f, c in cov.items() if c == "monitored"}, with_cards)
        self.assertEqual({f for f, c in cov.items() if c == "chain_in_development"},
                         {"Third Party Risk", "Strategic", "Information Technology"})
        self.assertEqual({f for f, c in cov.items() if c == "not_externally_monitored"},
                         {"Model", "Data Management", "Corporate Financial", "Human Capital and People"})

    def test_bad_config_is_refused(self):
        good = (CONFIG / "risk_families.csv").read_text()
        for bad in (good.replace("Third Party Risk,", "Vendor Risk,"), good.replace(",chain_in_development,", ",planned,", 1)):
            with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
                f.write(bad)
            with self.assertRaises(ValueError):
                EX.load_risk_families(Path(f.name))
        lines = (CONFIG / "card_lines.csv").read_text()
        for bad in (lines.replace("Legal and Regulatory Compliance,,Regulatory", "Legal and Regulatory Compliance,Credit,Regulatory", 1),
                    lines.replace(",Business Continuity,,", ",Operational,,", 1)):
            with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
                f.write(bad)
            with self.assertRaises(ValueError):
                EX.load_card_families(Path(f.name))

    def test_line_table_rows_must_agree_on_the_subfamily(self):
        table = S13.load_line_table()
        bad = {**table, "XE-MEMBER": [table["XE-MEMBER"][0], dict(table["XE-MEMBER"][1], risk_subfamily="Liquidity")]}
        self.assertTrue(any("XE-MEMBER: risk_subfamily differs" in e for e in S13.check_line_table(bad, list(table))))


class Export(unittest.TestCase):
    def test_items_carry_the_card_lines_families(self):
        want = EX.load_card_families()
        for it in PUBLISHED["items"]:
            self.assertEqual({k: it[k] for k in ("risk_family", "risk_subfamily", "risk_category_legacy")}, want[it["card_id"]])

    def test_family_table_counts_cards_per_week_and_line(self):
        table = {f["family"]: f for f in PUBLISHED["risk_families"]}
        self.assertEqual(len(table), 12)
        for w in ("2026-10-19", "2026-10-26", "2026-11-02"):
            for fam, f in table.items():
                n = {}
                for i in PUBLISHED["items"]:
                    if i["snapshot"] == w and i["risk_family"] == fam:
                        n[i["business_line"]] = n.get(i["business_line"], 0) + 1
                self.assertEqual(f["cards"][w], n, (w, fam))

    def test_an_event_on_two_families_carries_both(self):
        ev = {"event_id": "EV9", "title": "t"}
        items = [{"id": "a", "snapshot": "w", "card_id": "A", "risk_family": "Legal and Regulatory Compliance", "risk_subfamily": None,
                  "event_manual": {"events": [ev]}},
                 {"id": "b", "snapshot": "w", "card_id": "B", "risk_family": CSFR, "risk_subfamily": "Credit", "event_manual": {"events": [ev]}},
                 {"id": "c", "snapshot": "w", "card_id": "C", "risk_family": "Strategic", "risk_subfamily": None, "event_manual": {"events": []}}]
        order = {f: n for n, f in enumerate(EX.FAMILY_NAMES)}
        (out,) = EX.event_table(items, order)
        self.assertEqual((out["record_ids"], out["risk_families"], out["risk_subfamilies"]),
                         (["a", "b"], [CSFR, "Legal and Regulatory Compliance"], ["Credit"]))


class Validator(unittest.TestCase):
    def test_published_file_passes(self):
        self.assertEqual(validate(PUBLISHED).returncode, 0)

    def test_family_rules(self):
        it = next(i for i in PUBLISHED["items"] if i["id"] == "ficc-gsd-03")
        csfr = next(i for i in PUBLISHED["items"] if i["id"] == "ficc-gsd-02")
        for bad, msg in ((dict(it, risk_family="Regulatory"), "not one of the 12"),
                         (dict(it, risk_subfamily="Credit"), "is not allowed for Legal and Regulatory Compliance"),
                         (dict(csfr, risk_subfamily="Collateral"), "is not one of"),
                         (dict(csfr, risk_subfamily="Credit"), "card_lines.csv")):
            data = copy.deepcopy(PUBLISHED)
            data["items"] = [bad if (i["id"], i["snapshot"]) == (bad["id"], bad["snapshot"]) else i for i in data["items"]]
            res = validate(data)
            self.assertEqual(res.returncode, 1, res.stdout)
            self.assertIn(msg, res.stdout)
        data = copy.deepcopy(PUBLISHED)
        next(f for f in data["risk_families"] if f["family"] == "Business Continuity")["coverage"] = "chain_in_development"
        res = validate(data)
        self.assertEqual(res.returncode, 1)
        self.assertIn("has cards but coverage", res.stdout)

    def test_strategic_ai_adoption_subfamily(self):
        VO = module(REPO / "docs/data/validate_output.py", "validate_output_fam")
        self.assertEqual(VO.family_errors("Strategic", "AI adoption"), [])
        self.assertTrue(VO.family_errors("Strategic", "Credit"))
        self.assertTrue(VO.family_errors("Model", "AI adoption"))
        strategic = next(f for f in EX.build(EX.WEEKS)["risk_families"] if f["family"] == "Strategic")
        self.assertEqual([(s["name"], s["planned"]) for s in strategic["subfamilies"]], [("AI adoption", True)])
        self.assertEqual(strategic["coverage"], "chain_in_development")         # "AI adoption · chain planned" until a card exists


if __name__ == "__main__":
    unittest.main()
