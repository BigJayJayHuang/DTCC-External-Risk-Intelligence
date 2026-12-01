"""docs/index.html Time range ("Last 30 days" vs "Selected week") with the published risk_output.json, in headless Chrome.

Rules: the window is the 30 days ending on the selected week's Sunday (as the headline strip); each card once, with the
selected week's score; summary counts match the cards; Kalshi only from the selected week's snapshot (a market not live
then, e.g. the settled KXJOINJENSENHUANG on Nov 23, is not shown); headline strip top 5 merged by story_id; card Details
list news from every week in the window, published in it, newest first; "Selected week" is exactly the single-week view.
Needs a local Chrome (skipped otherwise); no Playwright."""
import functools, html, http.server, json, re, shutil, subprocess, tempfile, threading, unittest
from pathlib import Path

from .paths import PROJECT

REPO = PROJECT.parent
PUBLISHED = json.loads((REPO / "docs/data/risk_output.json").read_text())
CHROME = next((p for p in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", shutil.which("google-chrome") or "",
                           shutil.which("chromium") or "") if p and Path(p).exists()), None)
WEEKS = ("2026-11-16", "2026-11-23")
LINES = ("FICC", "ECS")
LEVEL = {"High": "High", "Medium": "Medium", "Low": "Low", "NoNews": "no relevant news found"}

PROBE = r"""<script>
setTimeout(()=>{const out={}, app=()=>document.getElementById("app");
 const view=(snap,range,L)=>{state.snap=snap;state.range=range;state.line=L;state.sev="All";state.fam="All";state.region="All";renderList();};
 for(const snap of %(weeks)s) for(const L of %(lines)s){
  view(snap,"week",L); const first=app().innerHTML;
  for(const range of ["week","30"]){
   view(snap,range,L); const hd=document.getElementById("hl-dialog"); if(hd&&hd.open) hd.close(); const w=rangeWindow(), items=itemsForLine(L), d=x=>new Date(x).toISOString().slice(0,10);
   const t0=hlTiles()[0]; if(t0){openHeadline(t0,null);} const dlg=document.getElementById("hl-dialog");
   out[[snap,range,L].join("|")]={window:[d(w.start),d(w.end)],
    tags:[...app().querySelectorAll(".hltile .ln")].map(x=>x.innerText), tagsData:hlTiles().map(t=>t.line_tag),
    popupSub:t0&&dlg?dlg.querySelector(".sub").innerText:"", popupTag:t0?t0.line_tag:"",
    topLabel:(app().querySelector(".sumcol h3")||{}).textContent||"",
    cards:[...app().querySelectorAll(".list [data-open]")].map(b=>[b.dataset.open,b.dataset.snap]),
    items:items.map(i=>[i.id,i.snapshot,i.score,i.lvl]), sum:app().querySelector(".sumrow").innerText.replace(/\s+/g," "),
    tiles:[...app().querySelectorAll(".hltile")].map(t=>t.innerText.replace(/\s+/g," ").trim()),
    boxes:items.filter(i=>i.mv).map(i=>[i.id,i.mv.rows.map(r=>[r.market_ticker,r.p_yes,r.big_move])]),
    horizon:horizonOdds(state.snap,L).map(r=>[r.market_ticker,r.snapshot,r.prob_as_of,r.big_move]),
    details:items.filter(i=>i.status==="scored").map(i=>{const x=windowed(i);
      return {id:i.id,win:!!x.win,n:x.related.length,disp:x.newsDisplay.map(e=>({top:!!e.top,pin:!!e.pinned,published:e.published||null,snapshot:e.snapshot||null,excluded:!!e.excluded}))};})};
  }
  view(snap,"30",L); view(snap,"week",L); out[[snap,"back",L].join("|")]={same:app().innerHTML===first};
 }
 const pre=document.createElement("pre");pre.id="probe";pre.textContent=JSON.stringify(out);document.body.appendChild(pre);},1500);
</script></body>"""


@unittest.skipUnless(CHROME, "needs a local Chrome")
class TimeRange(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        site = Path(cls.tmp.name)
        (site / "data").mkdir()
        shutil.copy(REPO / "docs/data/risk_output.json", site / "data/risk_output.json")
        page = (REPO / "docs/index.html").read_text(encoding="utf-8")
        probe = PROBE % {"weeks": json.dumps(WEEKS), "lines": json.dumps(LINES)}
        (site / "index.html").write_text(page.replace("</body>", probe, 1), encoding="utf-8")

        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a):
                pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(site)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            res = subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={site / 'prof'}", "--window-size=1280,900",
                                  "--virtual-time-budget=8000", "--dump-dom", f"http://127.0.0.1:{server.server_address[1]}/index.html#ficc"],
                                 capture_output=True, text=True, timeout=120)
        finally:
            server.shutdown(); server.server_close()
        m = re.search(r'<pre id="probe">(.*?)</pre>', res.stdout, re.S)
        if not m:
            raise RuntimeError("page probe did not run: " + res.stderr[-500:])
        cls.out = json.loads(html.unescape(m.group(1)))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def v(self, snap, rng, line):
        return self.out[f"{snap}|{rng}|{line}"]

    def published(self, snap, line):
        return {i["id"]: i for i in PUBLISHED["items"] if i["snapshot"] == snap and i["business_line"] == line}

    def test_window_is_the_30_days_ending_on_the_selected_sunday(self):
        self.assertEqual(self.v("2026-11-23", "30", "FICC")["window"], ["2026-10-31", "2026-11-29"])
        self.assertEqual(self.v("2026-11-16", "30", "FICC")["window"], ["2026-10-24", "2026-11-22"])
        strip = {(s["snapshot"], s["range"]): s for s in PUBLISHED["headline_strip"]}
        for w in WEEKS:                                                       # same window as the export's headline strip
            self.assertEqual(self.v(w, "30", "ECS")["window"], [strip[(w, "30")]["window_start"], strip[(w, "30")]["window_end"]])

    def test_each_card_once_with_the_selected_weeks_score(self):
        for w in WEEKS:
            for line in LINES:
                pub = self.published(w, line)
                for rng in ("week", "30"):
                    v = self.v(w, rng, line)
                    ids = [c[0] for c in v["cards"]]
                    self.assertEqual(len(ids), len(set(ids)), (w, rng, line))
                    self.assertEqual(sorted(ids), sorted(pub), (w, rng, line))
                    self.assertTrue(all(c[1] == w for c in v["cards"]), (w, rng, line))
                    for id_, snap, score, _ in v["items"]:
                        p = pub[id_]
                        want = p["shock"] * p["vulnerability"] if p.get("status") == "scored" and p.get("shock") is not None and p.get("vulnerability") is not None else None
                        self.assertEqual((snap, score), (w, want), (w, rng, id_))

    def test_summary_counts_match_the_cards(self):
        for key, v in self.out.items():
            if "|back|" in key:
                continue
            for lvl, text in LEVEL.items():
                n = sum(1 for i in v["items"] if i[3] == lvl)
                m = re.search(rf"(\d+) {text}", v["sum"])
                self.assertEqual(int(m.group(1)) if m else 0, n, (key, lvl, v["sum"]))

    def test_kalshi_only_from_the_selected_weeks_snapshot(self):
        for w in WEEKS:
            odds = {r["market_ticker"]: r for r in PUBLISHED["market_odds"] if r["snapshot"] == w}
            for line in LINES:
                v = self.v(w, "30", line)
                for _, rows in v["boxes"]:
                    for ticker, p, big in rows:
                        self.assertIn(ticker, odds, (w, line))
                        self.assertEqual((round(odds[ticker]["prob_as_of"], 3), odds[ticker]["big_move"]), (p, big), (w, ticker))
                for ticker, snap, p, big in v["horizon"]:
                    self.assertEqual((snap, p, big), (w, odds[ticker]["prob_as_of"], odds[ticker]["big_move"]))
                self.assertEqual(v["boxes"], self.v(w, "week", line)["boxes"])
                self.assertEqual(v["horizon"], self.v(w, "week", line)["horizon"])
        huang = "KXJOINJENSENHUANG-27JAN-NVDA"
        nov23 = [t for line in LINES for rng in ("week", "30") for _, rows in self.v("2026-11-23", rng, line)["boxes"] for t, *_ in rows]
        nov23 += [r[0] for line in LINES for rng in ("week", "30") for r in self.v("2026-11-23", rng, line)["horizon"]]
        self.assertNotIn(huang, nov23)                                        # settled Nov 23: not live at the Nov 29 close
        nov16 = [t for _, rows in self.v("2026-11-16", "30", "ECS")["boxes"] for t, *_ in rows]
        self.assertIn(huang, nov16)                                           # still live at the Nov 22 close

    def test_headline_strip_top_five_merged_by_story(self):
        tiles = self.v("2026-11-23", "30", "FICC")["tiles"]
        self.assertEqual(len(tiles), 5)
        outlets = [int(re.search(r"(\d+) outlets", t).group(1)) for t in tiles]
        self.assertEqual(outlets, sorted(outlets, reverse=True))
        self.assertTrue(tiles[0].startswith("Microsoft declares Code Red") and "135 outlets" in tiles[0], tiles[0])
        self.assertTrue(tiles[1].startswith("Nvidia reinstates Jensen Huang") and "101 outlets" in tiles[1], tiles[1])
        self.assertEqual(sum("Microsoft" in t for t in tiles), 1)            # msft-outage once (Nov 9 + Nov 23 rows)
        self.assertEqual(sum("Jensen Huang" in t for t in tiles), 1)         # nvidia-huang once
        self.assertEqual(len(self.v("2026-11-23", "week", "FICC")["tiles"]), 4)   # the selected week alone: its own 4 approved

    def test_details_news_from_the_window_newest_first(self):
        for w in WEEKS:
            start, end = self.v(w, "30", "FICC")["window"]
            for line in LINES:
                for d in self.v(w, "30", line)["details"]:
                    self.assertTrue(d["win"])
                    dates = [e["published"] for e in d["disp"]]
                    self.assertTrue(all(start <= x <= end for x in dates), (w, d["id"]))
                    self.assertEqual(dates, sorted(dates, reverse=True), (w, d["id"]))
                    self.assertTrue(all(e["snapshot"] <= w for e in d["disp"]))
                    self.assertTrue(all(e["snapshot"] == w for e in d["disp"] if e["pin"]))     # cited by the selected week's card
                    self.assertFalse([e for e in d["disp"] if e["top"] and e["excluded"]])
                for d in self.v(w, "week", line)["details"]:
                    self.assertFalse(d["win"])                                # selected week: the card's own news, as before
        liq = next(d for d in self.v("2026-11-23", "30", "ECS")["details"] if d["id"] == "ecs-nscc-liq")
        own = next(d for d in self.v("2026-11-23", "week", "ECS")["details"] if d["id"] == "ecs-nscc-liq")
        self.assertGreater(liq["n"], own["n"])
        self.assertEqual({e["snapshot"] for e in liq["disp"]}, {"2026-11-02", "2026-11-09", "2026-11-16", "2026-11-23"})   # Nov 2 week: news from Oct 31 on

    def test_tiles_say_dtcc_and_the_popup_dtcc_wide(self):
        seen = 0
        for key, v in self.out.items():
            if "|back|" in key:
                continue
            self.assertEqual(v["tags"], ["DTCC" if t == "DTCC-wide" else t for t in v["tagsData"]], key)
            self.assertNotIn("DTCC-wide", v["tags"], key)
            if v["popupTag"] == "DTCC-wide":
                self.assertIn("· DTCC-wide", v["popupSub"], key); seen += 1
        self.assertGreater(seen, 0)

    def test_summary_label_follows_the_range(self):
        for w in WEEKS:
            for line in LINES:
                self.assertEqual(self.v(w, "week", line)["topLabel"], "Top this week")
                self.assertEqual(self.v(w, "30", line)["topLabel"], "Top in this period")

    def test_selected_week_is_exactly_the_single_week_view(self):
        for w in WEEKS:
            for line in LINES:
                self.assertTrue(self.out[f"{w}|back|{line}"]["same"], (w, line))     # 30 days, then back: identical page
                v = self.v(w, "week", line)
                self.assertEqual(v["window"], [w, self.v(w, "30", line)["window"][1]])


if __name__ == "__main__":
    unittest.main()
