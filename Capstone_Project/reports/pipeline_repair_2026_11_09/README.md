# Data and news pipeline repair

Checked: **2026-11-09** · Branch: `feat/news-source-repair-20261109`

## Summary

This round addresses the data-update, news-evidence and run-status issues raised in three screenshots. The screenshots were only used locally and not uploaded to AWS; AWS/paid model calls in this round: **0**. The fixes are on a separate review branch, not merged to main, and no models were retrained and no historical scores, quarterly V or manual event sign-offs were changed.

| Issue | Work completed | Verified result and limits |
|---|---|---|
| The daily job shows red and was read as all updates stopping | Report snapshot publication status separately from source completeness; failed requests still raise alerts | In the latest online job checked, collection, validation and publication succeeded and only the final partial-source check failed; this does not show that “10 everything stopped after October 28” |
| CFTC News source broken | Following the official notice that the RSS feed was retired, switched to the dated official announcement index, keeping the same source ID | HTTP 200; 37 announcements, latest published November 9. The index is not full text |
| One RDS weekly report returning 404 rolled back the other weekly reports | Each period CSV is written independently; recent gaps are retried; partial-success status is kept | All 8 sources obtained the October 16, 23 and 30 files; two UK SFTR reports obtained the November 6 file. The latest file for 6 EU/UK EMIR reports is still 404 |
| Mortgage rates and volumes not connected to the daily scoring inputs | Added FRED mortgage rates; the scoring reader merges the latest database records; the daily job refreshes the current-year Cboe file and keeps historical files | Mortgage rates through November 5; Cboe through November 6, 63 new venue-day records. The 2018–2025 original files are unchanged |
| Official news not in the weekly process, many routine notices | Connected the daily official news.csv to the weekly process; kept strict matching and added broad-keyword candidate recall with an exclusion audit | New candidates only enter the review queue and do not directly create confirmed events; see the reproducible results below |
| Unclear Google redirects and summary/full-text scope | Keep existing summaries and sources; fetch full text only from legitimate, accessible publisher links; truncated text is explicitly labelled article_excerpt | The 85 Google candidates in this run still have titles only and must not be treated as read in full. Of three official articles spot-checked, two returned HTTP 403 and one failed text extraction; none of the restrictions were bypassed |
| Dates or deduplication may lose evidence | Restrict the publication-date window first, then fetch text; never use collection time as the publication date; duplicate news merges sources, keywords and card hints | Date exclusions and deduplication both keep an audit; identical titles over a longer period are no longer treated directly as duplicates |
| Failed model calls might be billed twice | Persist the reserved amount before each call; block new paid weekly batches while unreconciled or interrupted records exist | The existing unknown-cost reservation of **USD 0.092103** is kept; that request was not retried in this round |

### Latest data and test scope

This round is a **targeted local refresh** from the review-branch seed snapshot, not a full restore or replacement of the persistent online database. Of 23 distinct sources, 17 fully succeeded and 6 partially succeeded;`failed_sources` the 6 items in it are exactly these 6 partially successful sources and must not be counted twice. New 4,586 records, 23 revised; database integrity and foreign-key checks passed. The full local validation snapshot is kept in this worktree and did not replace the shared `data-latest` publication.

| Input | Latest observation date in this run |
|---|---|
| DGS10,BAA10Y | 2026-11-05 |
| SOFR, EFFR,VIXCLS | 2026-11-06 |
| MORTGAGE30US | 2026-11-05 |
| Cboe total market volume | 2026-11-06 |

Data freshness is not the same as complete weekly coverage. DGS10 and BAA10Y only returned data through Thursday this time; the scoring side keeps its existing full-week check, and no Friday data is fabricated.`market_refresh_live.json` records the state at the first Cboe refresh,`final_market_input_audit.json` records the state after the later FRED update; the two are different stages of this validation.

The original 16-card V is now **6 PQD cards and 10 real public proxy series**; public proxies are not measured values of DTCC internal buffers, and the main panel contains no simulated V. Availability still follows source lags; for example, FICC-GSD-11 uses 2026Q1 on this check date and cannot be forced to the not-yet-available Q2. In the event register, EV0007 is also active, and EV0006 is the leading event for the relevant cards; “only one event in effect” is not accurate. No new events were back-signed or fabricated in this round.

### Candidate recall and delivery

The first live collection produced 85 Google candidates, and strict phrase filtering excluded all 113 official announcements that week. Review found these included an NSCC ETF check adjustment, a 17ad-22 exemption notice and CFTC settlement-related announcements, so broad-keyword recall was added. **These are only business/regulatory candidates that need review; they do not establish negative risk or a transmission path.**

After the fix, 91 of the 113 official announcements that week were kept as candidates and 22 excluded; together with the 85 Google candidates there are **176** in total (46 with summaries, 130 title only). Different official URLs are not merged because of similar titles, to avoid wrongly deleting differently numbered government notices or similar rule notices from different exchanges. The offline replay is in [candidate_replay.json](evidence/candidate_replay.json) and the full candidate queue in [candidate_review_queue.csv](data/candidate_review_queue.csv). The replay uses only titles, summaries and dates actually collected in this round; it generates no news and calls no model. Broad screening raises recall but also adds noise; mechanisms, original text and human confirmation still need checking.

All material is in this folder:`data/` is the limited-scope real input and candidate queue;`evidence/` holds network responses, time ranges, tests and protected-file checks. The health status in the release package is generated before upload, as `not_confirmed`; only the GitHub recovery artifact after upload records `published`; the two stages must not be mixed. The Cboe recovery artifact is uploaded separately, keeping the download-folder contract of the original database artifact.

**195 validation tests + 39 database tests all passed, 234 in total; both workflows pass actionlint. 98 protected files are byte-identical to the baseline.** Reproduction and test commands and results are in [acceptance.json](evidence/acceptance.json). From `Capstone_Project/` run the following checks, which **do not call AWS**:

```bash
python reports/pipeline_repair_2026_11_09/replay_candidates.py
python -m validation.refresh_scoring_inputs --audit
python -m validation.weekly_news_run --week-start 2026-11-02 --cap 3 --collect-only
```

The third collects public news again over the network; the first two only check local material. Deployment requires reviewing and merging the corresponding branch; no new scheduled model calls were enabled in this round.

