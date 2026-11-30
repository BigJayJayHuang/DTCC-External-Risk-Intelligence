# In the headlines

The week's biggest market, big-company and financial-system stories, shown as a slim strip at the top of the dashboard
for context. **Display only:** nothing here is read by scoring, and the strip does not change any card.

This pipeline is separate from the card news pipeline (`validation/weekly_news_run.py`, `validation/google_news.py`,
`data/events/...`). It has its own config (`headlines/config/`) and its own outputs (`data/headlines/<week>/`). It only
reuses the RSS-parsing code of `validation/google_news.py`. No model or Bedrock calls.

## Weekly steps

```bash
# 1. Collect (only after the week has ended, Sunday 23:59 US Eastern)
/opt/anaconda3/bin/python3.13 Capstone_Project/headlines/collect_headlines.py --week 2026-11-16
# 2. Look at the top undecided candidates
/opt/anaconda3/bin/python3.13 Capstone_Project/headlines/headlines_todo.py --week 2026-11-16
# 3. Approve up to 5 stories per week in config/headlines_approved.csv, then check the file
/opt/anaconda3/bin/python3.13 Capstone_Project/headlines/approvals.py check
# 4. Export and validate the dashboard file
python3 docs/data/export_risk_output.py && python3 docs/data/validate_output.py docs/data/risk_output.json
```

A re-run reuses the saved Google responses (`--refetch` fetches again; `--offline` uses saved files only, with no network).
If GDELT was unreachable, run step 1 again later: Google is not fetched again, and GDELT heat is added. The weeks of
2026-11-02 to 11-16 were built with Google-only heat (GDELT throttled this machine with HTTP 429); each run_log.json notes
adding GDELT heat as a future enhancement.

## What the collector does

1. **Google News RSS**: one date-bounded search per query in `config/queries.json`: plain queries, plus each big company
   combined with CEO / outage / selloff / shares / record / cyberattack. The search is padded by one day on each side,
   then only items published Monday 00:00 to Sunday 23:59:59 US Eastern are kept. The client sends an honest User-Agent,
   makes one request every 3 seconds, and backs off on HTTP 429 (30, 90, 240 s). If it is still limited, collection
   stops, `complete` is false and the exit code is 2. Obvious noise (sports, entertainment, celebrity, product reviews and
   deals, "Is X down" trackers) is dropped and listed in `filtered_out.csv`. The patterns are in `config/settings.json`.
2. **Stories**: connected components over two kinds of edge.
   - Headline word overlap: Jaccard >= 0.3 on lower-case words of 3+ letters, minus `stop_words` and `generic_words`,
     with at least 2 words shared.
   - A shared distinctive entity (`entities`) plus event keyword (`event_keywords`), published within a day of each
     other, with some word overlap.

   Single linkage can chain unrelated stories through bridging headlines (e.g. "Microsoft rules out cyberattack in
   outage"). So a component of more than 150 articles is re-split by word overlap alone at Jaccard 0.4, then 0.5, and
   so on. `run_log.json` lists each re-split. `outlets` counts distinct outlets, with syndicated copies (headline Jaccard
   >= 0.8 with an earlier article from another outlet) counted once.
3. **GDELT DOC 2.0 heat** for the 40 biggest stories with at least 3 outlets. The query uses 2–4 distinctive terms,
   exact UTC bounds of the ET week, and English sources.
   - `ArtList`: `gdelt_outlets` = distinct domains (at most 250 articles).
   - `TimelineVol` (the week plus the 7 days before it): `peak_day` and `peak_vs_prior` = peak / average of the 7 prior
     days (empty when that average is 0).

   About one request every 5.5 s. 200 responses are cached in `data/headlines/<week>/gdelt/`. After 3 consecutive
   failures the run continues with Google-only heat, `run_log.json` says `gdelt.state: unreachable`, and `peak_day`
   comes from the busiest ET day in Google.
4. **Manual merges** (`config/manual_merges.json`, analyst-decided): each entry lists automatic cluster ids of one week
   (the `base_cluster_id` column of `articles.csv`) to combine into one story with its own `merged_cluster_id`
   (`HL<yyyymmdd>-m<name>`). Outlets (syndicated copies once), sources and dates are recomputed, and the merged story
   is a normal candidate, so you approve it by `merged_cluster_id`. Use it when wording varies too much for the word
   overlap rule, e.g. a market-wide selloff: the Nov 5–6 tech selloff was spread over 54 small clusters and is now
   `HL20261102-mtechselloff` (39 outlets). If a listed id no longer exists (the clustering or noise rules changed), the
   collector stops and names it. The week of Nov 16 has a second one, `HL20261116-maiselloff` (31 clusters, 39 outlets):
   the AI selloff from the Dow's 860-point drop on Nov 17 to the S&P 500 and Dow falling into correction on Nov 20.
   A merged story's sources are ranked by tier, then the articles published on its peak day, then date, so the pop-up
   leads with the peak-day coverage. All other stories keep tier, then date. An entry may also pin `lead_sources`
   (article ids from `articles.csv`, or URLs): those are listed first, in that order, and the rest follow the rule. A
   pinned article may be a syndicated copy (e.g. the Reuters original of a wire story first seen elsewhere): it then takes
   the place of the article it was collapsed into, which becomes its copy, so listed sources still equal counted outlets.
   A pin that is not an article of the story stops the collector.
5. **Candidates**: `headline_candidates.csv`, sorted by max(outlets, gdelt_outlets), then peak_vs_prior. It keeps
   stories with outlets >= 3, at most 30 rows.

## Files per week (`data/headlines/<week>/`)

| File | Committed | What |
|---|---|---|
| `headline_candidates.csv` | yes | cluster_id, top_headline, outlets, gdelt_outlets, peak_day, peak_vs_prior, articles, first_seen, last_seen, matched_queries, sample_sources (JSON: outlet, headline, url, date), heat_source, gdelt_query |
| `candidate_clusters.json` | yes | per candidate: all sources (one per outlet, ranked official / major media / other), outlet names, GDELT domains and daily volume (the export reads this) |
| `articles.csv`, `filtered_out.csv` | yes | every in-week article with its cluster, `base_cluster_id` (before manual merges) and `copy_of`; dropped noise with the reason |
| `run_log.json` | yes | window, counts, noise by reason, re-splits, GDELT state, settings hash, fetch manifest |
| `raw/`, `gdelt/` | no (git-ignored) | saved Google RSS responses and GDELT cache, so re-runs are reproducible locally |

## Approval (`config/headlines_approved.csv`)

One row per decided story: `week, cluster_id, story_id, display_title, why_it_matters, risk_family, risk_subfamily,
line_tag, related_card_ids, kalshi_ticker, approved, added_by, added_on`.

- `approved`: Y publishes; N means looked at and declined (`headlines_todo.py` stops listing it); blank is a draft.
- `story_id` (optional): use the same id when you approve the same story in two weeks. The 30-day strip also merges
  rows whose headlines overlap (Jaccard >= 0.5).
- Rules (`approvals.py check`):
  - `display_title`: at most 10 words.
  - `why_it_matters`: one sentence.
  - `risk_family` / `risk_subfamily`: as in the Kalshi watchlist.
  - `line_tag`: a dashboard line (FICC, ECS, ...) or DTCC-wide.
  - `related_card_ids`: known cards.
  - `kalshi_ticker`: on `prediction_markets/config/kalshi_watchlist.csv`.
  - `cluster_id`: one of that week's candidates.
  - At most 5 approved per week.

## Dashboard

The export (`headlines_export.py`, called by `docs/data/export_risk_output.py`) writes two keys to the dashboard file.

- `headlines`: the approved rows of the exported weeks. Each row has its top 5 sources and the Kalshi price of that week
  when the ticker has one in that week's `market_odds`.
- `headline_strip`: per snapshot and Time range, the top 5 stories by heat.
  - "Selected week" uses that week only.
  - "Last 30 days" (also 90 days / all time) uses rows dated (peak day) within the window ending on the selected week's
    Sunday, and never anything after it.
  - The same story shows once: outlets combined (distinct), its date range, and the latest week's wording. Kalshi comes
    from the selected week.

The page shows the strip above "By business line | Across DTCC" in both views, and hides it when there are none.

## Future enhancements

- **GDELT heat** for 2026-11-02 to 11-16: these weeks were built with Google-only heat because GDELT throttled this machine
  (HTTP 429). Re-run `collect_headlines.py` for each week from another network. Saved Google responses are reused, and
  approvals keep their cluster_ids as long as the clustering inputs are unchanged.
- **Automatic market-move merge** (not built; manual merges cover it for now). Market-wide selloffs are worded too
  differently for word overlap, so they scatter into dozens of one-article clusters. Proposed rule:
  1. Normalise spelling variants: sell-off / sell off -> selloff; Mag 7 / Magnificent Seven -> one token.
  2. Take headlines that name a market (Nasdaq, S&P 500, Dow, Wall Street, tech / AI / chip stocks, Magnificent 7) with a
     down-move word (selloff, rout, plunge, tumble, crash, worst day, correction, wipes / erases) and no up-move word
     (surge, rebound, rally, higher, jumps).
  3. Count them per ET day and call a day busy when its count is at least max(3 x the week's median, 10).
  4. Merge clusters where at least half the articles are such headlines on a run of consecutive busy days.

  Simulated on the saved data, this finds Nov 5–6 (38 outlets) and Nov 20 (27 outlets before the hand-picked
  additions), and nothing in the week of Nov 9. Building it would change some cluster_ids, so manual merges and
  approvals would need re-checking (`approvals.py check` flags stale ids).
