"""'In the headlines' pipeline: week bounds, clustering, syndication collapse, GDELT fallback, approval validation,
30-day window and story merging, export. Offline (fake Google / GDELT responses), standard library only.

    /opt/anaconda3/bin/python3.13 -m unittest discover -s Capstone_Project/headlines -p "test_*.py"
"""
import copy, csv, email.utils, importlib.util, json, sys, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hl_core as C  # noqa: E402
import gdelt as G  # noqa: E402
import collect_headlines as CH  # noqa: E402
import approvals as A  # noqa: E402
import headlines_export as HX  # noqa: E402
import headlines_todo as TODO  # noqa: E402

_vspec = importlib.util.spec_from_file_location("validate_output_hl", C.PROJECT.parent / "docs" / "data" / "validate_output.py")
VO = importlib.util.module_from_spec(_vspec); _vspec.loader.exec_module(VO)

NOW = datetime(2026, 11, 29, 22, 0, tzinfo=timezone.utc)
NO_MERGES = Path("/nonexistent/manual_merges.json")      # fixtures never use the real config/manual_merges.json
WEEK = "2026-11-16"


def settings(**over):
    s = copy.deepcopy(C.load_settings())
    s["google"]["min_request_interval_seconds"] = 0
    s["gdelt"]["min_request_interval_seconds"] = 0
    for k, v in over.items():
        s[k].update(v)
    return s


def art(i, title, outlet="Outlet A", when="2026-11-17T15:00:00+00:00", tier="other"):
    d = datetime.fromisoformat(when)
    return {"id": f"a{i:03d}", "title": title, "outlet": outlet, "outlet_key": C.outlet_key(outlet), "published_utc": when,
            "date_et": d.astimezone(C.ET).date().isoformat(), "url": f"https://news.google.com/rss/articles/{i}", "tier": tier,
            "queries": ["q"], "groups": ["markets"]}


def rss(items):
    out = ['<?xml version="1.0"?><rss version="2.0"><channel><title>t</title>']
    for n, (title, outlet, host, when) in enumerate(items):
        pub = email.utils.format_datetime(datetime.fromisoformat(when))
        out.append(f"<item><title>{title} - {outlet}</title><link>https://news.google.com/rss/articles/X{abs(hash((title, outlet))) % 10**9}</link>"
                   f"<pubDate>{pub}</pubDate><description>{title}</description><source url=\"https://{host}\">{outlet}</source></item>")
    out.append("</channel></rss>")
    return "".join(out).encode()


STORY = [("Nvidia shares tumble after earnings miss guidance", "Reuters", "reuters.com", "2026-11-19T21:00:00+00:00"),
         ("Nvidia shares tumble after earnings miss guidance", "Yahoo Finance", "finance.yahoo.com", "2026-11-19T22:00:00+00:00"),
         ("Nvidia stock tumbles as earnings guidance disappoints", "CNBC", "cnbc.com", "2026-11-19T21:30:00+00:00"),
         ("Nvidia earnings: chip giant tumbles on weak guidance", "Barron's", "barrons.com", "2026-11-20T01:00:00+00:00"),
         ("Why Nvidia shares tumble after earnings", "Investopedia", "investopedia.com", "2026-11-20T12:00:00+00:00"),
         ("Nvidia earnings tumble guidance worries investors", "SEC.gov", "sec.gov", "2026-11-20T13:00:00+00:00"),
         ("Lakers beat Celtics in NBA thriller", "ESPN", "espn.com", "2026-11-18T03:00:00+00:00"),
         ("Is ChatGPT down right now?", "Tom's Guide", "tomsguide.com", "2026-11-18T03:00:00+00:00"),
         ("Nvidia shares tumble before the week started", "Reuters", "reuters.com", "2026-11-16T04:30:00+00:00"),   # Sun 23:30 ET
         ("Nvidia shares tumble on Monday morning open", "AP News", "apnews.com", "2026-11-16T05:00:00+00:00")]    # Mon 00:00 ET


class FakeGoogle:
    def __init__(self, body, statuses=None):
        self.body, self.statuses, self.calls = body, list(statuses or []), []

    def __call__(self, url):
        self.calls.append(url)
        st = self.statuses.pop(0) if self.statuses else 200
        return st, (self.body if st == 200 else b"")


def gdelt_ok(url):
    if "ArtList" in url:
        return 200, json.dumps({"articles": [{"domain": f"site{i}.com"} for i in range(12)]}).encode()
    days = [f"202611{d:02d}T000000Z" for d in range(9, 23)]
    vals = [1.0] * 7 + [1.0, 2.0, 3.0, 8.0, 4.0, 2.0, 1.0]
    return 200, json.dumps({"timeline": [{"series": "Volume Intensity", "data": [{"date": d, "value": v} for d, v in zip(days, vals)]}]}).encode()


class WeekBounds(unittest.TestCase):
    def test_et_bounds_standard_and_daylight_time(self):
        s, e = C.week_bounds("2026-11-16")
        self.assertEqual(s.isoformat(), "2026-11-16T00:00:00-05:00")
        self.assertEqual(e.isoformat(), "2026-11-23T00:00:00-05:00")
        s, _ = C.week_bounds("2026-10-26")                         # still daylight time (EDT)
        self.assertEqual(s.astimezone(timezone.utc).isoformat(), "2026-10-26T04:00:00+00:00")
        ts = lambda x: datetime.fromisoformat(x)
        self.assertFalse(C.in_week(ts("2026-11-16T04:59:59+00:00"), WEEK))   # Sun 23:59:59 ET before
        self.assertTrue(C.in_week(ts("2026-11-16T05:00:00+00:00"), WEEK))
        self.assertTrue(C.in_week(ts("2026-11-23T04:59:59+00:00"), WEEK))    # Sun 23:59:59 ET
        self.assertFalse(C.in_week(ts("2026-11-23T05:00:00+00:00"), WEEK))
        with self.assertRaises(ValueError):
            C.week_bounds("2026-11-17")

    def test_search_is_padded_and_items_filtered_strictly(self):
        self.assertEqual(C.search_query("Wall Street", WEEK, 1), "Wall Street after:2026-11-14 before:2026-11-24")
        s = settings()
        items = GN_items(STORY)
        arts, outside = CH.articles_in_week(items, WEEK, s)
        self.assertEqual(outside, 1)                               # Sunday 23:30 ET dropped, Monday 00:00 ET kept
        self.assertIn("Nvidia shares tumble on Monday morning open", [a["title"] for a in arts])

    def test_unfinished_week_is_refused(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaises(SystemExit):
            CH.build("2026-11-23", settings(), [("markets", "x")], Path(d), FakeGoogle(rss(STORY)), now=NOW, merges_path=NO_MERGES)


def GN_items(rows):
    return [{**i, "group": "markets", "query": "Nvidia shares"} for i in CH.GN.parse_rss(rss(rows), {})]


class Clustering(unittest.TestCase):
    def setUp(self):
        self.s = settings()

    def test_word_overlap_and_entity_keyword_edges(self):
        arts = C.annotate([art(1, "Nvidia shares tumble after earnings miss"), art(2, "Nvidia shares tumble after weak earnings"),
                           art(3, "Microsoft Azure outage hits thousands of customers"),
                           art(4, "Microsoft says cloud services restored after the outage"),
                           art(5, "Treasury yields climb as investors weigh jobs data")], self.s)
        self.assertGreaterEqual(C.jaccard(arts[0]["words"], arts[1]["words"]), 0.3)
        self.assertLess(C.jaccard(arts[2]["words"], arts[3]["words"]), 0.3)        # joined by Microsoft + outage instead
        groups = [sorted(a["id"] for a in (arts[i] for i in g)) for g in C.cluster(arts, 0.3)]
        self.assertIn(["a001", "a002"], groups)
        self.assertIn(["a003", "a004"], groups)
        self.assertIn(["a005"], groups)

    def test_connected_components_chain(self):
        arts = C.annotate([art(1, "alpha bravo charlie delta"), art(2, "charlie delta echo foxtrot"), art(3, "echo foxtrot golf hotel")], self.s)
        self.assertEqual(len(C.cluster(arts, 0.3)), 1)

    def test_generic_words_and_two_shared_words(self):
        s = self.s
        arts = C.annotate([art(1, "Nvidia stock falls"), art(2, "Microsoft stock falls"), art(3, "Nvidia Huang"), art(4, "Nvidia")], s)
        self.assertEqual(arts[0]["words"], frozenset({"nvidia"}))                 # stock / falls are generic words
        self.assertEqual(len(C.cluster(arts, 0.3, s["clustering"])), 4)            # one shared word is not enough

    def test_entity_keyword_edge_needs_same_or_next_day(self):
        s = self.s
        a = art(1, "Microsoft Azure outage hits thousands of customers", when="2026-11-16T15:00:00+00:00")
        b = art(2, "Microsoft says cloud services restored after the outage", when="2026-11-20T15:00:00+00:00")
        self.assertEqual(len(C.cluster(C.annotate([a, b], s), 0.3, s["clustering"])), 2)

    def test_oversized_component_is_resplit(self):
        s = self.s
        story_a = [art(i, f"Chase bank online outage customers {w}") for i, w in enumerate(["alpha", "bravo", "charlie", "delta"])]
        story_b = [art(10 + i, f"Huang return nvidia chief board {w}") for i, w in enumerate(["alpha", "bravo", "charlie", "delta"])]
        bridge = [art(20, "Chase outage customers nvidia huang return")]       # chains A and B at Jaccard 0.3
        arts = C.annotate(story_a + story_b + bridge, s)
        self.assertEqual(len(C.cluster(arts, 0.3, {**s["clustering"], "max_cluster_articles": None})), 1)
        log = {}
        groups = C.cluster(arts, 0.3, {**s["clustering"], "max_cluster_articles": 6}, log)
        sizes = sorted(len(g) for g in groups)
        self.assertEqual(sizes[-2:], [4, 4])
        self.assertEqual(log["oversized_split"][0], {"articles": 9, "resplit_jaccard": 0.4})

    def test_words_rule(self):
        self.assertEqual(C.words("Nvidia's CEO says AI is up", C.stop_set(self.s)), frozenset({"nvidia", "ceo"}))

    def test_noise_filter(self):
        r = C.compile_noise(self.s)
        self.assertEqual(r("Lakers beat Celtics in NBA thriller", "Some Paper"), "sports")
        self.assertEqual(r("Is ChatGPT down right now?", "Tom's Guide"), "outage_tracker")
        self.assertEqual(r("Best early Black Friday deals on AirPods", "CNET"), "product_review")
        self.assertEqual(r("Apple’s AirTag 2 4-Pack hits record low $69.99", "9to5Toys"), "product_review")
        self.assertIsNone(r("Treasury yields hit record low as investors flee", "Reuters"))
        self.assertEqual(r("Apple’s AirPods Pro 3 Hit Record-Low $149 Price Ahead of Black Friday 2026", "CNET"), "product_review")
        self.assertEqual(r("Taylor Swift tour boosts local economy", "Fortune"), "celebrity")
        self.assertEqual(r("Anything", "ESPN"), "sports (outlet)")
        self.assertIsNone(r("SEC review of tokenization rule draws comments", "Reuters"))
        self.assertIsNone(r("Microsoft Azure outage disrupts banks", "Reuters"))


JSC = Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc")


@unittest.skipUnless(JSC.exists(), "JavaScriptCore (macOS) not available")
class TileDates(unittest.TestCase):
    """docs/index.html hlDate (tiles and pop-up): one date, same-month range, compact cross-month / cross-year range."""

    def test_date_labels(self):
        import subprocess
        page = (C.PROJECT.parent / "docs" / "index.html").read_text(encoding="utf-8")
        lines = page.splitlines()
        start = next(i for i, l in enumerate(lines) if l.startswith("function hlDate("))
        end = next(i for i in range(start, len(lines)) if lines[i].rstrip().endswith("}") and "return" in lines[i])
        src = "\n".join([next(l for l in lines if l.startswith("const toDate=")), next(l for l in lines if l.startswith("const shortDay=")),
                         *lines[start:end + 1]])
        cases = {("2026-11-19", "2026-11-19"): "Nov 19", ("2026-11-16", "2026-11-23"): "Nov 16–23",
                 ("2026-10-30", "2026-11-04"): "Oct 30–Nov 4", ("2026-12-28", "2027-01-03"): "Dec 28–Jan 3",
                 ("2025-11-30", "2026-11-04"): "Nov 30–Nov 4"}
        script = src + "\n" + "\n".join(f'print(hlDate({{date_from:"{a}",date_to:"{b}"}}));' for a, b in cases)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "t.js"; f.write_text(script, encoding="utf-8")
            out = subprocess.run([str(JSC), str(f)], capture_output=True, text=True, timeout=30).stdout.splitlines()
        self.assertEqual(out, list(cases.values()))
        self.assertNotIn(" – ", "".join(out))                                             # no spaced dash anywhere


class ManualMerges(unittest.TestCase):
    def test_merge_rules(self):
        groups, ids = [[0, 1], [2], [3, 4]], ["HL20261116-aaaaaa", "HL20261116-bbbbbb", "HL20261116-cccccc"]
        m = [{"week": WEEK, "merged_cluster_id": "HL20261116-mstory", "cluster_ids": ["HL20261116-aaaaaa", "HL20261116-bbbbbb"]},
             {"week": "2026-11-09", "merged_cluster_id": "HL20261109-mother", "cluster_ids": ["x", "y"]}]   # other week: ignored
        out, log = C.apply_manual_merges(WEEK, groups, ids, m)
        self.assertEqual(out, [([0, 1, 2], "HL20261116-mstory"), ([3, 4], "HL20261116-cccccc")])
        self.assertEqual(log, [{"merged_cluster_id": "HL20261116-mstory", "clusters": 2, "articles": 3}])
        bad = [{"week": WEEK, "merged_cluster_id": "HL20261116-mstory", "cluster_ids": ["HL20261116-aaaaaa", "HL20261116-gone00"]}]
        with self.assertRaises(ValueError):
            C.apply_manual_merges(WEEK, groups, ids, bad)                          # stale id after a clustering change
        with self.assertRaises(ValueError):
            C.apply_manual_merges(WEEK, groups, ids, [{**m[0], "merged_cluster_id": "story"}])

    def test_peak_day_ranking(self):
        arts = [art(1, "a", "Other Daily", "2026-11-16T15:00:00+00:00"), art(2, "b", "Reuters", "2026-11-16T16:00:00+00:00", "major_media"),
                art(3, "c", "CNBC", "2026-11-20T15:00:00+00:00", "major_media"), art(4, "d", "Reuters", "2026-11-20T18:00:00+00:00", "major_media"),
                art(5, "e", "SEC.gov", "2026-11-17T15:00:00+00:00", "official"), art(6, "f", "Small Blog", "2026-11-20T12:00:00+00:00")]
        plain = [a["id"] for a in C.rank_sources(arts)]
        peak = [a["id"] for a in C.rank_sources(arts, "2026-11-20")]
        self.assertEqual(plain, ["a005", "a002", "a003", "a001", "a006"])                 # tier, then date (Reuters: its Nov 16 article)
        self.assertEqual(peak, ["a005", "a003", "a004", "a006", "a001"])                  # tier, then peak-day articles, then date
        self.assertNotIn("a002", peak)                                                    # Reuters represented by its peak-day article

    def test_lead_sources_unit(self):
        arts = [art(1, "a", "Reuters", "2026-11-19T10:00:00+00:00", "major_media"), art(2, "b", "CNBC", "2026-11-19T11:00:00+00:00", "major_media"),
                art(3, "c", "Small Blog", "2026-11-18T11:00:00+00:00"), art(4, "d", "Reuters", "2026-11-17T09:00:00+00:00", "major_media")]
        ranked = C.rank_sources(arts, "2026-11-19")
        out = C.apply_lead_sources(ranked, arts, ["a003", arts[3]["url"]])                  # by id, then by URL; a non-top article
        self.assertEqual([a["id"] for a in out], ["a003", "a004", "a002"])                  # pinned first in order; outlets once
        self.assertEqual([a["id"] for a in C.apply_lead_sources(ranked, arts, [])], [a["id"] for a in ranked])
        with self.assertRaises(ValueError):
            C.apply_lead_sources(ranked, arts, ["nope"])

    def test_lead_sources_in_build_and_export(self):
        s = settings()
        early = [(f"Payment network outage disrupts card payments in {x}", o, h, f"2026-11-17T{t}:00:00+00:00")
                 for x, o, h, t in (("Ohio", "Reuters", "reuters.com", 14), ("Texas", "Axios", "axios.com", 15), ("Iowa", "Local Wire", "localwire.com", 16))]
        peak = [(f"Banks report card glitch as processor halts {x} transactions", o, h, f"2026-11-19T{t}:00:00+00:00")
                for x, o, h, t in (("morning", "CNBC", "cnbc.com", 15), ("evening", "Bloomberg", "bloomberg.com", 16),
                                   ("weekend", "Tiny Blog", "tinyblog.com", 17), ("online", "Town Paper", "townpaper.com", 18))]
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); q = [("markets", "Nvidia shares")]
            CH.build(WEEK, s, q, d / "wk", FakeGoogle(rss(STORY + early + peak)), skip_gdelt=True, now=NOW, merges_path=NO_MERGES)
            with open(d / "wk" / "articles.csv") as f:
                arts = list(csv.DictReader(f))
            pay = sorted({a["base_cluster_id"] for a in arts if "payment" in a["title"].lower() or "processor" in a["title"].lower()})
            lead = [next(a for a in arts if a["outlet"] == o)["id"] for o in ("Local Wire", "Axios")]   # two non-peak articles
            mf = d / "merges.json"
            entry = {"week": WEEK, "merged_cluster_id": "HL20261116-mpay", "cluster_ids": pay, "lead_sources": lead}
            mf.write_text(json.dumps({"merges": [entry]}))
            CH.build(WEEK, s, q, d / "wk", FakeGoogle(b""), skip_gdelt=True, now=NOW, merges_path=mf)
            m = json.loads((d / "wk" / "candidate_clusters.json").read_text())["clusters"]["HL20261116-mpay"]
            self.assertEqual([x["outlet"] for x in m["sources"]], ["Local Wire", "Axios", "CNBC", "Bloomberg", "Reuters", "Tiny Blog", "Town Paper"])
            self.assertTrue(m["source_order"].startswith("2 pinned lead_sources first"))
            (d / WEEK).mkdir()
            for f_ in ("headline_candidates.csv", "candidate_clusters.json"):
                (d / WEEK / f_).write_bytes((d / "wk" / f_).read_bytes())
            ap, watch = d / "ap.csv", d / "watch.csv"
            with ap.open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=A.COLUMNS); w.writeheader(); w.writerow({**GOOD, "cluster_id": "HL20261116-mpay", "kalshi_ticker": ""})
            watch.write_text(",".join(A.WL.COLUMNS) + "\n")
            rows, strip = HX.export([WEEK], [], CARDS, ap, d, watch)
            self.assertEqual([x["outlet"] for x in rows[0]["top_sources"][:2]], ["Local Wire", "Axios"])
            mf.write_text(json.dumps({"merges": [{**entry, "lead_sources": ["not-an-article"]}]}))
            with self.assertRaises(SystemExit):                                              # a stale pin stops the run
                CH.build(WEEK, s, q, d / "wk", FakeGoogle(b""), skip_gdelt=True, now=NOW, merges_path=mf)

    def test_pinned_syndicated_copy_replaces_its_original(self):
        s = settings()
        wire = [("Banks halt card payments after processor outage spreads", o, h, f"2026-11-19T{t}:00:00+00:00")   # one wire story
                for o, h, t in (("Wire Daily", "wiredaily.com", 10), ("Reuters", "reuters.com", 12))]
        own = [(f"Payment network outage disrupts card payments in {x}", o, h, f"2026-11-17T{t}:00:00+00:00")
               for x, o, h, t in (("Ohio", "Axios", "axios.com", 14), ("Texas", "Local Wire", "localwire.com", 15), ("Iowa", "Town Paper", "townpaper.com", 16))]
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); q = [("markets", "Nvidia shares")]
            CH.build(WEEK, s, q, d / "wk", FakeGoogle(rss(STORY + wire + own)), skip_gdelt=True, now=NOW, merges_path=NO_MERGES)
            with open(d / "wk" / "articles.csv") as f:
                arts = list(csv.DictReader(f))
            reuters = next(a for a in arts if a["outlet"] == "Reuters" and "processor" in a["title"])
            self.assertTrue(reuters["copy_of"])                                                   # collapsed into Wire Daily
            ids = sorted({a["base_cluster_id"] for a in arts if "card payments" in a["title"]})
            mf = d / "merges.json"
            mf.write_text(json.dumps({"merges": [{"week": WEEK, "merged_cluster_id": "HL20261116-mpay", "cluster_ids": ids,
                                                  "lead_sources": [reuters["id"]]}]}))
            CH.build(WEEK, s, q, d / "wk", FakeGoogle(b""), skip_gdelt=True, now=NOW, merges_path=mf)
            m = json.loads((d / "wk" / "candidate_clusters.json").read_text())["clusters"]["HL20261116-mpay"]
            outlets = [x["outlet"] for x in m["sources"]]
            self.assertEqual(outlets[0], "Reuters")
            self.assertNotIn("Wire Daily", outlets)                                               # shown under Reuters instead
            self.assertEqual(len(m["sources"]), m["outlets"])
            self.assertEqual(sorted(m["outlet_names"]), sorted(C.outlet_key(o) for o in outlets))
            with open(d / "wk" / "articles.csv") as f:
                after = {a["outlet"]: a for a in csv.DictReader(f) if "processor" in a["title"]}
            self.assertEqual((after["Reuters"]["copy_of"], after["Wire Daily"]["copy_of"]), ("", reuters["id"]))

    def test_sources_match_outlets_for_every_story(self):
        """Every committed week: listed sources == counted outlets, for every story (the fixture case is the test above)."""
        files = sorted(C.DATA_DIR.glob("*/candidate_clusters.json"))
        self.assertTrue(files)
        for p in files:
            for cid, c in json.loads(p.read_text())["clusters"].items():
                self.assertEqual(len(c["sources"]), c["outlets"], f"{p.parent.name} {cid}")
                self.assertEqual(len({C.outlet_key(x["outlet"], C.load_settings()["outlet_aliases"]) for x in c["sources"]}), c["outlets"])

    def test_merged_story_sources_peak_first_others_unchanged(self):
        s = settings()
        early = [(f"Payment network outage disrupts card payments in {x}", o, h, f"2026-11-17T{t}:00:00+00:00")   # not syndicated copies
                 for x, o, h, t in (("Ohio", "Reuters", "reuters.com", 14), ("Texas", "Axios", "axios.com", 15), ("Iowa", "Local Wire", "localwire.com", 16))]
        peak = [(f"Banks report card glitch as processor halts {x} transactions", o, h, f"2026-11-19T{t}:00:00+00:00")
                for x, o, h, t in (("morning", "CNBC", "cnbc.com", 15), ("evening", "Bloomberg", "bloomberg.com", 16),
                                   ("weekend", "Tiny Blog", "tinyblog.com", 17), ("online", "Town Paper", "townpaper.com", 18))]
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            q = [("markets", "Nvidia shares")]
            rows0, _ = CH.build(WEEK, s, q, d / "wk", FakeGoogle(rss(STORY + early + peak)), skip_gdelt=True, now=NOW, merges_path=NO_MERGES)
            before = json.loads((d / "wk" / "candidate_clusters.json").read_text())["clusters"]
            with open(d / "wk" / "articles.csv") as f:
                arts = list(csv.DictReader(f))
            pay = sorted({a["base_cluster_id"] for a in arts if "payment" in a["title"].lower() or "processor" in a["title"].lower()})
            self.assertEqual(len(pay), 2)
            mf = d / "merges.json"
            mf.write_text(json.dumps({"merges": [{"week": WEEK, "merged_cluster_id": "HL20261116-mpay", "cluster_ids": pay}]}))
            CH.build(WEEK, s, q, d / "wk", FakeGoogle(b""), skip_gdelt=True, now=NOW, merges_path=mf)
            after = json.loads((d / "wk" / "candidate_clusters.json").read_text())["clusters"]
            m = after["HL20261116-mpay"]
            self.assertEqual(m["peak_day"], "2026-11-19")
            self.assertEqual([x["outlet"] for x in m["sources"]],                                          # tier, peak day first, date
                             ["CNBC", "Bloomberg", "Reuters", "Axios", "Tiny Blog", "Town Paper", "Local Wire"])
            for cid, c in after.items():                                                                    # every other story unchanged
                if cid != "HL20261116-mpay":
                    self.assertEqual(c["sources"], before[cid]["sources"]); self.assertEqual(c["source_order"], "tier, then date")
            # the export keeps that order for the merged story
            (d / WEEK).mkdir()
            for f_ in ("headline_candidates.csv", "candidate_clusters.json"):
                (d / WEEK / f_).write_bytes((d / "wk" / f_).read_bytes())
            ap = d / "ap.csv"
            with ap.open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=A.COLUMNS); w.writeheader(); w.writerow({**GOOD, "cluster_id": "HL20261116-mpay", "kalshi_ticker": ""})
            watch = d / "watch.csv"
            watch.write_text(",".join(A.WL.COLUMNS) + "\n")
            rows, strip = HX.export([WEEK], [], CARDS, ap, d, watch)
            self.assertEqual([x["outlet"] for x in rows[0]["top_sources"][:3]], ["CNBC", "Bloomberg", "Reuters"])
            tile = next(e for e in strip if e["range"] == "week")["tiles"][0]
            self.assertEqual([x["outlet"] for x in tile["top_sources"][:3]], ["CNBC", "Bloomberg", "Reuters"])

    def test_build_merges_recounts_and_approvals_accept(self):
        s = settings()
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            extra = [("Payment network outage disrupts card payments nationwide", o, h, "2026-11-18T15:00:00+00:00")
                     for o, h in (("Reuters", "reuters.com"), ("CNBC", "cnbc.com"), ("Axios", "axios.com"))]
            CH.build(WEEK, s, [("markets", "Nvidia shares")], d / "wk", FakeGoogle(rss(STORY + extra)), skip_gdelt=True, now=NOW,
                     merges_path=d / "none.json")
            with open(d / "wk" / "articles.csv") as f:
                arts = list(csv.DictReader(f))
            base = sorted({a["base_cluster_id"] for a in arts})
            self.assertGreaterEqual(len(base), 2)
            mf = d / "merges.json"
            mf.write_text(json.dumps({"merges": [{"week": WEEK, "merged_cluster_id": "HL20261116-mtest", "cluster_ids": base}]}))
            rows, log = CH.build(WEEK, s, [("markets", "Nvidia shares")], d / "wk", FakeGoogle(b""), skip_gdelt=True, now=NOW,
                                 merges_path=mf)
            self.assertEqual(rows[0]["cluster_id"], "HL20261116-mtest")
            self.assertEqual(rows[0]["articles"], len(arts))                        # every article of the listed clusters
            self.assertEqual(log["clusters"]["manual_merges"][0]["clusters"], len(base))
            self.assertIn("future_enhancement", log["gdelt"])
            row = {**GOOD, "cluster_id": "HL20261116-mtest", "kalshi_ticker": ""}
            (d / WEEK).mkdir(); (d / WEEK / "headline_candidates.csv").write_bytes((d / "wk" / "headline_candidates.csv").read_bytes())
            self.assertEqual(A.errors([row], CARDS, TICKERS, lambda w: A.candidate_ids(w, d)), [])


class Syndication(unittest.TestCase):
    def test_copies_count_once(self):
        s = settings()
        arts = C.annotate([art(1, "Bank payment outage hits millions of customers", "Associated Press", "2026-11-17T10:00:00+00:00"),
                           art(2, "Bank payment outage hits millions of customers", "Local Paper", "2026-11-17T11:00:00+00:00"),
                           art(3, "Bank payment outage hits millions of customers", "Other Daily", "2026-11-17T12:00:00+00:00"),
                           art(4, "Payment outage at bank leaves millions unable to pay", "Reuters", "2026-11-17T13:00:00+00:00"),
                           art(5, "Bank outage: what customers should do now", "Reuters", "2026-11-17T14:00:00+00:00")], s)
        out = C.independent_outlets(arts, 0.8)
        self.assertEqual(out, {"associated press", "reuters"})
        self.assertEqual(arts[1]["copy_of"], "a001")
        self.assertEqual(arts[2]["copy_of"], "a001")
        self.assertIsNone(arts[3]["copy_of"])
        summ = C.summarize(WEEK, arts, s)
        self.assertEqual(summ["outlets"], 2)
        self.assertEqual(summ["articles"], 5)

    def test_outlet_aliases(self):
        self.assertEqual(C.outlet_key("Bloomberg.com", C.load_settings()["outlet_aliases"]), C.outlet_key("Bloomberg", C.load_settings()["outlet_aliases"]))


class GdeltHeat(unittest.TestCase):
    def test_peak_stats(self):
        daily = {f"2026-11-{d:02d}": 1.0 for d in range(9, 16)}
        daily.update({"2026-11-16": 2.0, "2026-11-19": 8.0})
        self.assertEqual(C.peak_stats(daily, WEEK), ("2026-11-19", 8.0))
        self.assertEqual(C.peak_stats({"2026-11-19": 3.0}, WEEK), ("2026-11-19", None))   # no prior coverage: no ratio

    def test_cache_and_success(self):
        s = settings()
        calls = []
        with tempfile.TemporaryDirectory() as d:
            gd = G.Gdelt(s, Path(d), fetch=lambda u: (calls.append(u), gdelt_ok(u))[1], sleep=lambda x: None)
            h = G.story_heat(gd, ["nvidia", "earnings"], WEEK)
            self.assertEqual((h["gdelt_outlets"], h["peak_day"], h["peak_vs_prior"], h["gdelt_status"]), (12, "2026-11-19", 8.0, "ok"))
            self.assertIn("sourcelang%3Aenglish", calls[0])
            self.assertIn("startdatetime=20261116050000", calls[0])                 # Monday 00:00 ET in UTC
            self.assertIn("enddatetime=20261123045959", calls[0])
            gd2 = G.Gdelt(s, Path(d), fetch=lambda u: self.fail("cached responses must be reused"), sleep=lambda x: None)
            self.assertEqual(G.story_heat(gd2, ["nvidia", "earnings"], WEEK)["gdelt_outlets"], 12)

    def test_unreachable_gives_up_and_backs_off(self):
        s = settings()
        slept = []
        with tempfile.TemporaryDirectory() as d:
            gd = G.Gdelt(s, Path(d), fetch=lambda u: (429, b""), sleep=slept.append)
            for _ in range(5):
                h = G.story_heat(gd, ["nvidia", "earnings"], WEEK)
            self.assertTrue(gd.unreachable)
            self.assertIsNone(h["gdelt_outlets"]); self.assertIsNone(h["peak_vs_prior"])
            self.assertEqual(slept[:len(s["gdelt"]["backoff_seconds_on_429"])], s["gdelt"]["backoff_seconds_on_429"])
            self.assertEqual(gd.log["failed"], s["gdelt"]["max_consecutive_failures"])   # then no more requests
            self.assertFalse(any(Path(d).iterdir()))                                  # failures are not cached

    def test_time_budget_stops_a_throttled_run(self):
        s = settings(gdelt={"max_minutes": 1, "max_consecutive_failures": 99})
        t = [0.0]
        def fetch(u):
            t[0] += 40                                                             # every answer is slow
            return gdelt_ok(u)
        with tempfile.TemporaryDirectory() as d:
            gd = G.Gdelt(s, Path(d), fetch=fetch, sleep=lambda x: None, clock=lambda: t[0])
            G.story_heat(gd, ["nvidia", "earnings"], WEEK)                          # 80 s used: both calls made
            h = G.story_heat(gd, ["apple", "outage"], WEEK)
            self.assertTrue(gd.log["time_budget_reached"])
            self.assertEqual(gd.log["requests"], 2)
            self.assertIsNone(h["gdelt_outlets"])

    def test_build_falls_back_to_google_only(self):
        s = settings(candidates={"min_outlets": 3})
        with tempfile.TemporaryDirectory() as d:
            rows, log = CH.build(WEEK, s, [("markets", "Nvidia shares")], Path(d), FakeGoogle(rss(STORY)),
                                 gdelt_fetch=lambda u: (None, b""), sleep=lambda x: None, now=NOW, merges_path=NO_MERGES)
            self.assertEqual(log["gdelt"]["state"], "unreachable")
            self.assertIn("Google-only", log["gdelt"]["note"])
            self.assertTrue(rows)
            top = rows[0]
            self.assertEqual((top["heat_source"], top["gdelt_outlets"], top["peak_vs_prior"]), ("google", "", ""))
            self.assertEqual(top["peak_day"], "2026-11-19")                          # busiest ET day in Google
            self.assertEqual(log["google"]["noise_by_reason"], {"sports (outlet)": 1, "outage_tracker": 1})
            with open(Path(d) / "headline_candidates.csv") as f:
                self.assertEqual(next(csv.reader(f))[:11], ["cluster_id", "top_headline", "outlets", "gdelt_outlets", "peak_day", "peak_vs_prior",
                                                            "articles", "first_seen", "last_seen", "matched_queries", "sample_sources"])
            srcs = json.loads(top["sample_sources"])
            self.assertEqual(srcs[0]["outlet"], "SEC.gov")                           # official first, then major media
            self.assertEqual(set(srcs[0]), {"outlet", "headline", "url", "date"})
            # a re-run reuses the saved RSS (no Google request) and adds GDELT heat
            g2 = FakeGoogle(b"")
            rows2, log2 = CH.build(WEEK, s, [("markets", "Nvidia shares")], Path(d), g2, gdelt_fetch=gdelt_ok, sleep=lambda x: None, now=NOW,
                                   merges_path=NO_MERGES)
            self.assertEqual(g2.calls, [])
            self.assertEqual(log2["gdelt"]["state"], "ok")
            self.assertEqual((rows2[0]["gdelt_outlets"], rows2[0]["peak_vs_prior"], rows2[0]["heat_source"]), (12, 8.0, "google+gdelt"))

    def test_google_backoff_and_blocked_network(self):
        s = settings()
        slept = []
        with tempfile.TemporaryDirectory() as d:
            g = FakeGoogle(rss(STORY), [429, 200])
            items, manifest, complete = CH.fetch_google(WEEK, [("markets", "q")], s, Path(d) / "raw", g, sleep=slept.append)
            self.assertTrue(complete); self.assertEqual(slept, [30]); self.assertEqual(len(g.calls), 2)
        with tempfile.TemporaryDirectory() as d, self.assertRaises(CH.NetworkBlocked):
            CH.fetch_google(WEEK, [("markets", "q")], s, Path(d) / "raw", lambda u: (None, b""), sleep=lambda x: None)
        with tempfile.TemporaryDirectory() as d:
            g = FakeGoogle(b"", [429, 429, 429, 429])
            _, manifest, complete = CH.fetch_google(WEEK, [("markets", "q"), ("markets", "r")], s, Path(d) / "raw", g, sleep=lambda x: None)
            self.assertFalse(complete); self.assertEqual(len(manifest), 1)          # stopped after back-off


# ---------------------------------------------------------------- approvals, window, merging, export
CARDS = {"FICC-GSD-02", "ECS-NSCC-LIQ", "XE-CYBER"}
TICKERS = {"KXTEST-1"}
GOOD = {"week": "2026-11-16", "cluster_id": "HL20261116-aaaaaa", "story_id": "", "display_title": "Nvidia slide hits equity markets",
        "why_it_matters": "A sharp equity drop raises NSCC margin calls.", "risk_family": "Clearing and Settlement Financial Risks",
        "risk_subfamily": "Liquidity", "line_tag": "ECS", "related_card_ids": "ECS-NSCC-LIQ", "kalshi_ticker": "KXTEST-1",
        "approved": "Y", "added_by": "Tester", "added_on": "2026-11-29"}


def cands(ids_by_week):
    return lambda w: ids_by_week.get(w)


class Approvals(unittest.TestCase):
    def check(self, **over):
        row = {**GOOD, **over}
        return A.errors([row], CARDS, TICKERS, cands({"2026-11-16": {"HL20261116-aaaaaa"}}))

    def test_good_row_and_committed_file(self):
        self.assertEqual(self.check(), [])
        self.assertEqual(A.load()[:0], [])                                          # committed file loads (header only today)
        self.assertEqual(A.errors(A.load()), [])

    def test_rules(self):
        cases = {"display_title": ("one two three four five six seven eight nine ten eleven", "at most 10"),
                 "why_it_matters": ("First sentence. Second sentence.", "one sentence"),
                 "risk_family": ("Market", "12 DTCC families"), "risk_subfamily": ("AI adoption", "not allowed"),
                 "line_tag": ("Enterprise", "line_tag"), "related_card_ids": ("NOPE-1", "unknown related_card_ids"),
                 "kalshi_ticker": ("KXNOPE", "kalshi_watchlist"), "cluster_id": ("HL20261116-zzzzzz", "candidates"),
                 "week": ("2026-11-17", "not a Monday"), "approved": ("yes", "Y, N or blank"), "added_on": ("29/11/2026", "YYYY-MM-DD"),
                 "story_id": ("bad id!", "story_id")}
        for field, (value, msg) in cases.items():
            errs = self.check(**{field: value})
            self.assertTrue(any(msg in e for e in errs), (field, errs))
        self.assertTrue(any("need a display_title" in e for e in self.check(display_title="")))
        self.assertEqual(self.check(approved="N", display_title="", why_it_matters="", risk_family="", line_tag="", risk_subfamily=""), [])
        self.assertTrue(any("DTCC-wide" in e for e in self.check(line_tag="All")))
        self.assertEqual(self.check(line_tag="DTCC-wide"), [])

    def test_week_without_candidates_duplicates_and_cap(self):
        self.assertTrue(any("no headline_candidates" in e for e in A.errors([{**GOOD, "week": "2026-11-09"}], CARDS, TICKERS, cands({}))))
        ids = {f"HL20261116-{i:06d}" for i in range(6)}
        rows = [{**GOOD, "cluster_id": c} for c in sorted(ids)]
        errs = A.errors(rows, CARDS, TICKERS, cands({"2026-11-16": ids}))
        self.assertTrue(any("6 approved headlines" in e for e in errs))
        self.assertEqual(A.errors(rows[:5], CARDS, TICKERS, cands({"2026-11-16": ids})), [])
        self.assertTrue(any("listed twice" in e for e in A.errors(rows[:1] * 2, CARDS, TICKERS, cands({"2026-11-16": ids}))))


def write_week(root: Path, week: str, clusters: dict):
    d = root / week
    d.mkdir(parents=True, exist_ok=True)
    with (d / "headline_candidates.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CH.CANDIDATE_COLUMNS); w.writeheader()
        for cid, c in clusters.items():
            w.writerow({"cluster_id": cid, "top_headline": c["top_headline"], "outlets": c["outlets"]})
    (d / "candidate_clusters.json").write_text(json.dumps({"week": week, "clusters": clusters}))


def cl(head, outlets, peak, pvp=None, gd=None, first=None, last=None, tiers=None):
    names = [f"outlet {o}" for o in outlets]
    tiers = tiers or ["other"] * len(names)
    return {"top_headline": head, "outlets": len(names), "outlet_names": names, "articles": len(names) * 2,
            "gdelt_outlets": None if gd is None else len(gd), "gdelt_domains": gd or [], "peak_day": peak, "peak_vs_prior": pvp,
            "first_seen": first or peak, "last_seen": last or peak,
            "sources": [{"outlet": n.title(), "headline": f"{head} ({n})", "url": f"https://example.com/{n.replace(' ', '')}", "date": peak, "tier": t}
                        for n, t in zip(names, tiers)]}


ODDS = [{"snapshot": "2026-11-16", "market_ticker": "KXTEST-1", "short_title": "Test market", "prob_as_of": 0.4, "change_7d_pts": 3.0,
         "big_move": False, "kalshi_url": "https://kalshi.com/markets/kxtest", "as_of_utc": "2026-11-23T05:00Z", "close_time": "2026-12-31T00:00Z"},
        {"snapshot": "2026-11-09", "market_ticker": "KXTEST-1", "short_title": "Test market", "prob_as_of": 0.2, "change_7d_pts": 0.0,
         "big_move": False, "kalshi_url": "https://kalshi.com/markets/kxtest", "as_of_utc": "2026-11-16T05:00Z", "close_time": "2026-12-31T00:00Z"}]


class ExportAndWindow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "headlines"
        write_week(self.root, "2026-10-19", {"HL20261019-old001": cl("Old bank cyberattack story", [1, 2, 3], "2026-10-23"),
                                             "HL20261019-edge01": cl("Stablecoin rule proposal draws fire", [4, 5, 6], "2026-10-24")})
        write_week(self.root, "2026-11-02", {"HL20261102-fed001": cl("Fed holds rates steady amid shutdown", [1, 2, 3, 4], "2026-11-04", 2.5)})
        write_week(self.root, "2026-11-09", {"HL20261109-nv0001": cl("Nvidia shares slide on AI spending fears", [1, 2, 3, 7], "2026-11-12", 3.0, ["a.com", "b.com"])})
        write_week(self.root, "2026-11-16", {
            "HL20261116-nv0002": cl("Nvidia earnings slide deepens AI selloff", [2, 3, 8, 9], "2026-11-19", 4.0, ["b.com", "c.com", "d.com"],
                                    tiers=["other", "major_media", "official", "other"]),
            "HL20261116-cyb001": cl("Major bank hit by ransomware attack", [1, 2, 3, 4, 5, 6], "2026-11-18", 1.5),
            "HL20261116-pay001": cl("Payment network outage disrupts card payments", [1, 2, 3], "2026-11-21")})
        write_week(self.root, "2026-11-23", {"HL20261123-late01": cl("Late week story after the window", [1, 2, 3, 4, 5, 6, 7, 8, 9], "2026-11-24")})
        rows = [
            {**GOOD, "week": "2026-10-19", "cluster_id": "HL20261019-old001", "display_title": "Bank cyberattack", "kalshi_ticker": ""},
            {**GOOD, "week": "2026-10-19", "cluster_id": "HL20261019-edge01", "display_title": "Stablecoin rule fight", "kalshi_ticker": ""},
            {**GOOD, "week": "2026-11-02", "cluster_id": "HL20261102-fed001", "display_title": "Fed holds steady", "kalshi_ticker": ""},
            {**GOOD, "week": "2026-11-09", "cluster_id": "HL20261109-nv0001", "story_id": "nvidia-ai", "display_title": "Nvidia slide",
             "why_it_matters": "Earlier wording.", "kalshi_ticker": "KXTEST-1"},
            {**GOOD, "week": "2026-11-16", "cluster_id": "HL20261116-nv0002", "story_id": "nvidia-ai", "display_title": "Nvidia selloff deepens",
             "why_it_matters": "Latest wording.", "kalshi_ticker": "KXTEST-1"},
            {**GOOD, "week": "2026-11-16", "cluster_id": "HL20261116-cyb001", "display_title": "Bank ransomware attack", "kalshi_ticker": "",
             "risk_family": "Cybersecurity and Information Protection", "risk_subfamily": "", "line_tag": "DTCC-wide", "related_card_ids": "XE-CYBER"},
            {**GOOD, "week": "2026-11-16", "cluster_id": "HL20261116-pay001", "approved": "N"},
            {**GOOD, "week": "2026-11-23", "cluster_id": "HL20261123-late01", "display_title": "Late story", "kalshi_ticker": ""}]
        self.approved = Path(self.tmp.name) / "approved.csv"
        with self.approved.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=A.COLUMNS); w.writeheader(); w.writerows(rows)
        self.watch = Path(self.tmp.name) / "watch.csv"
        with self.watch.open("w", newline="") as f:
            w = csv.writer(f); w.writerow(A.WL.COLUMNS)
            w.writerow(["KXTEST-1", "Clearing and Settlement Financial Risks", "Liquidity", "ECS", "ECS-NSCC-LIQ", "card", "x", "Y", "T", "2026-11-26"])
        self.weeks = ["2026-10-19", "2026-10-26", "2026-11-02", "2026-11-09", "2026-11-16"]
        self.rows, self.strip = HX.export(self.weeks, ODDS, CARDS, self.approved, self.root, self.watch)

    def tearDown(self):
        self.tmp.cleanup()

    def tiles(self, snap, rng):
        return next(e for e in self.strip if e["snapshot"] == snap and e["range"] == rng)["tiles"]

    def test_rows(self):
        self.assertEqual(len(self.rows), 6)                                        # Y rows of export weeks only (no N, no 11-23)
        self.assertNotIn("HL20261123-late01", [r["cluster_id"] for r in self.rows])
        nv = next(r for r in self.rows if r["cluster_id"] == "HL20261116-nv0002")
        self.assertEqual([s["tier"] for s in nv["top_sources"]], ["official", "major_media", "other", "other"])
        self.assertEqual(nv["heat"], 4)
        self.assertEqual(nv["kalshi"]["prob_as_of"], 0.4)                          # that week's own price
        self.assertEqual(next(r for r in self.rows if r["cluster_id"] == "HL20261109-nv0001")["kalshi"]["prob_as_of"], 0.2)
        self.assertIsNone(next(r for r in self.rows if r["cluster_id"] == "HL20261102-fed001")["kalshi"])   # no ticker

    def test_kalshi_never_borrowed(self):
        rows, _ = HX.export(self.weeks, [o for o in ODDS if o["snapshot"] != "2026-11-16"], CARDS, self.approved, self.root, self.watch)
        self.assertIsNone(next(r for r in rows if r["cluster_id"] == "HL20261116-nv0002")["kalshi"])

    def test_selected_week(self):
        t = self.tiles("2026-11-16", "week")
        self.assertEqual([x["title"] for x in t], ["Bank ransomware attack", "Nvidia selloff deepens"])   # heat 6, then 4
        self.assertEqual(t[1]["weeks"], ["2026-11-16"])
        self.assertEqual(t[1]["outlets"], 4)
        self.assertEqual(t[1]["date_from"], t[1]["date_to"])

    def test_30_days_window_and_merge(self):
        t = self.tiles("2026-11-16", "30")                                        # window 2026-10-24 .. 2026-11-22
        titles = [x["title"] for x in t]
        self.assertNotIn("Bank cyberattack", titles)                              # peak 10-23: the day before the window
        self.assertIn("Stablecoin rule fight", titles)                            # peak 10-24: first day of the window
        self.assertNotIn("Late story", titles)                                    # never after the window end
        nv = next(x for x in t if x["story_id"] == "nvidia-ai")
        self.assertEqual(titles.count("Nvidia selloff deepens"), 1)
        self.assertEqual(nv["title"], "Nvidia selloff deepens")
        self.assertEqual(nv["why_it_matters"], "Latest wording.")                 # latest week's wording
        self.assertEqual(nv["outlets"], 6)                                        # outlets 1,2,3,7 + 2,3,8,9 distinct
        self.assertEqual(nv["gdelt_outlets"], 4)                                  # a,b + b,c,d distinct
        self.assertEqual((nv["date_from"], nv["date_to"]), ("2026-11-12", "2026-11-19"))
        self.assertEqual((nv["peak_vs_prior"], nv["peak_vs_prior_day"]), (4.0, "2026-11-19"))
        self.assertEqual(nv["weeks"], ["2026-11-09", "2026-11-16"])
        self.assertEqual(nv["kalshi"]["snapshot"], "2026-11-16")                  # the window's latest snapshot
        self.assertEqual(len({s["outlet"] for s in nv["all_sources"]}), len(nv["all_sources"]))
        self.assertEqual(t[0]["title"], "Nvidia selloff deepens")                 # heat 6 (combined) ties ransomware 6; pvp 4.0 > 1.5
        self.assertLessEqual(len(t), 5)

    def test_earlier_snapshot_never_sees_later_weeks(self):
        t = self.tiles("2026-11-09", "30")
        self.assertTrue(all(w <= "2026-11-09" for x in t for w in x["weeks"]))
        nv = next(x for x in t if x["story_id"] == "nvidia-ai")
        self.assertEqual(nv["why_it_matters"], "Earlier wording.")
        self.assertEqual(nv["kalshi"]["prob_as_of"], 0.2)

    def test_merge_by_headline_overlap_without_story_id(self):
        s = C.load_settings()
        a = {"story_id": None, "top_headline": "Major bank hit by ransomware attack", "title": "Bank ransomware"}
        b = {"story_id": None, "top_headline": "Ransomware attack on major bank widens", "title": "Bank ransomware spreads"}
        c = {"story_id": None, "top_headline": "Fed holds rates steady", "title": "Fed holds"}
        self.assertTrue(HX.same_story(a, b, C.stop_set(s)))
        self.assertFalse(HX.same_story(a, c, C.stop_set(s)))

    def test_validator_accepts_and_rejects(self):
        data = {"market_odds": ODDS, "headlines": self.rows, "headline_strip": self.strip}
        snaps = set(self.weeks)
        self.assertEqual(VO.headline_errors(data, snaps), [])
        bad = copy.deepcopy(data)
        e = next(e for e in bad["headline_strip"] if e["snapshot"] == "2026-11-09" and e["range"] == "30")
        e["tiles"][0]["date_to"] = "2026-11-20"
        e["tiles"][0]["weeks"].append("2026-11-16")
        errs = VO.headline_errors(bad, snaps)
        self.assertTrue(any("Sunday" in x for x in errs) and any("after the snapshot" in x for x in errs), errs)

    def test_todo_lists_undecided(self):
        approved = A.load(self.approved)
        rows = TODO.todo("2026-11-16", approved, self.root)
        self.assertEqual(rows, [])                                                # Y, Y and N: all decided
        self.assertEqual(len(TODO.todo("2026-11-16", approved, self.root, include_decided=True)), 3)


if __name__ == "__main__":
    unittest.main()
