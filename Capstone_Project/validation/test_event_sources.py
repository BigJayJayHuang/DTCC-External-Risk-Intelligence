"""Register-event sources and wording in the export (display only): per-source lists from the review sheet, ranking,
resolved publisher URLs, hand-entered rows, "Reviewed" vs "Hand-entered" wording, and the validator rules. Offline."""
import copy, csv, importlib.util, json, tempfile, unittest
from pathlib import Path

from .paths import PROJECT

REPO = PROJECT.parent


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


EX = module(REPO / "docs/data/export_risk_output.py", "export_risk_output_ev")
VO = module(REPO / "docs/data/validate_output.py", "validate_output_ev")
DATA = EX.build(EX.WEEKS)
META, PROPOSALS = EX.load_register_meta(), EX.load_proposal_sources()


def item(week, rid):
    return next(i for i in DATA["items"] if (i["snapshot"], i["id"]) == (week, rid))


class Ranking(unittest.TestCase):
    def test_ev0015_review_sheet_sources_ranked(self):
        it = item("2026-11-16", "xe-cyber-ficc")
        srcs = [s for s in it["event_sources"] if s["event_id"] == "EV0015"]
        sheet = PROPOSALS[META["EV0015"]["proposal_id"]]
        self.assertEqual(len(srcs), len({s["url"] for s in sheet}))                       # one per URL, none lost
        tiers = [EX.TIER_RANK.get(s["tier"], 2) for s in srcs]
        self.assertEqual(tiers, sorted(tiers))                                             # official, then major media, then other
        order = [s["url"] for s in sheet]
        for t in set(tiers):                                                                # within a tier: the sheet's order
            urls = [s["url"] for s in srcs if EX.TIER_RANK.get(s["tier"], 2) == t]
            self.assertEqual(urls, sorted(urls, key=order.index))
        self.assertEqual([s["outlet"] for s in srcs[:2]], ["WSJ", "The Washington Post"])
        self.assertTrue(all(";" not in s["outlet"] and s["headline"] for s in srcs))
        self.assertTrue(all(s["redirect"] for s in srcs))                                   # Google links, none resolved yet

    def test_publisher_url_preferred_and_dedup(self):
        e = {"event_id": "EVX", "source_urls": [], "outlet": "", "source_tier": "other"}
        props = {"P1": [{"outlet": "B", "headline": "b", "url": "https://news.google.com/rss/articles/b", "source_tier": "other"},
                        {"outlet": "A", "headline": "a", "url": "https://www.sec.gov/a", "source_tier": "regulator"},
                        {"outlet": "B2", "headline": "b again", "url": "https://news.google.com/rss/articles/b", "source_tier": "other"}]}
        out = EX.event_sources(e, {"EVX": {"proposal_id": "P1", "review_status": "reviewed"}}, props,
                               {"https://news.google.com/rss/articles/b": "https://publisher.example/b"})
        self.assertEqual([(s["outlet"], s["url"], s["redirect"]) for s in out],
                         [("A", "https://www.sec.gov/a", False), ("B", "https://publisher.example/b", False)])

    def test_hand_entered_rows_split_in_parallel_else_domains(self):
        same = {"event_id": "EVH", "outlet": "SEC; Federal Register", "source_tier": "regulator",
                "source_urls": ["https://www.sec.gov/x", "https://www.federalregister.gov/y"]}
        self.assertEqual([s["outlet"] for s in EX.event_sources(same, {}, {}, {})], ["SEC", "Federal Register"])
        diff = dict(same, outlet="SEC press release")
        self.assertEqual([s["outlet"] for s in EX.event_sources(diff, {}, {}, {})], ["sec.gov", "federalregister.gov"])

    def test_corrected_sources_used_for_an_edit(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "review_2026-11-30.csv"
            with p.open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=["proposed_event_id", "decision", "sources", "corrected_sources"]); w.writeheader()
                w.writerow({"proposed_event_id": "P9", "decision": "edit", "sources": json.dumps([{"url": "https://a.example", "outlet": "A"}]),
                            "corrected_sources": json.dumps([{"url": "https://b.example", "outlet": "B", "source_tier": "official"}])})
            self.assertEqual(EX.load_proposal_sources(Path(d))["P9"][0]["outlet"], "B")


class Wording(unittest.TestCase):
    def test_reviewed_and_hand_entered(self):
        cyber = item("2026-11-16", "xe-cyber-ficc")
        self.assertEqual(cyber["what_happened"], "Reviewed event EV0015: Chase Bank hit by cyberattack affecting marketing data "
                                                 "(effective Nov 19, 2026) · 15 outlets: WSJ, The Washington Post, KQ2 +12 more")
        self.assertEqual(cyber["shock_method"], "Event rubric (reviewed register)")
        self.assertEqual(cyber["event_signal"]["url"], cyber["event_sources"][0]["url"])   # title links to the top source
        gsd03 = item("2026-11-02", "ficc-gsd-03")
        self.assertTrue(gsd03["what_happened"].startswith("Hand-entered event EV0006: "))
        self.assertEqual(gsd03["shock_method"], "Event rubric (hand-entered register)")
        self.assertEqual(EX.event_kind({"event_id": "X"}, {"X": {"entered_by": "llm-auto"}}), "llm")

    def test_no_raw_urls_and_scores_unchanged(self):
        self.assertFalse([i["id"] for i in DATA["items"] if "http" in (i.get("what_happened") or "")])
        published = json.loads((REPO / "docs/data/risk_output.json").read_text())
        key = lambda d: [(i["id"], i["snapshot"], i["shock"], i["vulnerability"], i["status"], i["show_on_main"]) for i in d["items"]]
        self.assertEqual(key(DATA), key(published))

    def test_front_sources_line_short_form(self):
        self.assertEqual(item("2026-11-16", "xe-cyber-ficc")["front_sources_line"], "WSJ, The Washington Post +13 more · NIST vulnerability database")
        self.assertEqual(item("2026-11-16", "xe-settlebank-ecs")["front_sources_line"], "The New York Times, Reuters +4 more · Nasdaq index data")
        self.assertFalse([i["id"] for i in DATA["items"] if ";" in (i.get("front_sources_line") or "")])
        sig = {"all_outlets": ["A", "B", "C"]}
        self.assertEqual(EX.short_front_sources("A; B; C · FRED (VIX) · B", sig, {"outlet": "A; B; C"}), "A, B +1 more · FRED (VIX)")
        self.assertEqual(EX.short_front_sources("Federal Register (SEC) · PQD", {"all_outlets": ["Federal Register (SEC)"]},
                                                {"outlet": "Federal Register (SEC)"}), "Federal Register (SEC) · PQD")   # single outlet: unchanged

    def test_federal_register_prefix_stripped(self):
        heads = {s["headline"] for i in DATA["items"] for s in i.get("event_sources", []) if s["outlet"] == "Federal Register"}
        self.assertTrue(heads and not any(h.startswith("Self-Regulatory Organizations") for h in heads))
        self.assertTrue(any(h.startswith("Order Instituting Proceedings") for h in heads))
        self.assertEqual(EX.FR_PREFIX.sub("", "Self-Regulatory Organizations; Fixed Income Clearing Corporation; Notice of X"), "Notice of X")

    def test_page_truncates_long_labels_with_a_tooltip(self):
        page = (REPO / "docs/index.html").read_text()
        self.assertIn("LABEL_MAX=100", page)
        self.assertIn('title="${esc(label)}"', page)

    def test_validator_rules(self):
        it = copy.deepcopy(item("2026-11-16", "xe-cyber-ficc"))
        self.assertEqual(VO.event_source_errors(it), [])
        bad = copy.deepcopy(it); bad["event_sources"][0]["outlet"] = "KQ2; NBC 5 Chicago"
        self.assertTrue(any("joined list" in e for e in VO.event_source_errors(bad)))
        bad = copy.deepcopy(it); bad["what_happened"] += " https://news.google.com/x"
        self.assertTrue(any("raw URL" in e for e in VO.event_source_errors(bad)))
        bad = copy.deepcopy(it); bad["front_sources_line"] = "KQ2; NBC 5 Chicago · NIST"
        self.assertTrue(any("joined outlet list" in e for e in VO.event_source_errors(bad)))
        bad = copy.deepcopy(it); bad["event_sources"].append(dict(bad["event_sources"][0]))
        self.assertTrue(any("listed twice" in e for e in VO.event_source_errors(bad)))


if __name__ == "__main__":
    unittest.main()
