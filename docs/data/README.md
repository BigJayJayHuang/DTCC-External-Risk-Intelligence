# Risk Horizon data hookup

The dashboard (`docs/index.html`) only displays data. It reads **one file**, which the risk model writes:

```
docs/data/risk_output.json
```

- The file is built from the scoring v1.3-indicator weekly outputs (`Capstone_Project/results/scoring/v1.3_indicator/`) by `python3 docs/data/export_risk_output.py`.
- To test any other file, use `?data=data/your_file.json`. `?data=mock_enterprise` opens the illustrative Enterprise-wide mock-up (`data/mock_enterprise_output.json`, built by `frontend_demo/make_mock_enterprise.py`): it adds an Enterprise-wide tab, a banner and "Illustrative" tags. The mock file is git-ignored (never published); see `frontend_demo/README.md`. Demo layout data lives outside `docs/`, in `frontend_demo/`, because everything under `docs/` is published.

To publish a new week:

1. Score it with `python -m validation.scoring_v1_3 score --week <Monday>` (from `Capstone_Project/`), then run `python3 docs/data/export_risk_output.py --week ...`.
2. Run `python3 docs/data/validate_output.py docs/data/risk_output.json`. It also checks the front layer: front text only when reviewed, word limits, fixed template text, and `front_so_now_what` / `front_chain_short` equal to the reviewed `card_playbook.csv` (`--playbook <file>` checks against another playbook, for local tests).
3. Commit and push to `main`. GitHub Pages updates in about a minute.

## File format

```jsonc
{
  "schema_version": "1.0",
  "generated_at": "2026-10-26T08:00:00-04:00",   // when the model ran (ISO 8601)
  "model_version": "v1.0",                        // optional, shown in the footer
  "sample": false,                                // true shows a "Sample data" badge

  "snapshots": [                                  // one per weekly run; any order
    {"id": "2026-10-26", "date": "2026-10-26", "label": "Week of Oct 26, 2026",
     "news_coverage": "manual_register_only"}     // or "headline_level_ai_screen" once the weekly news run covered the week
  ],

  "lines": {                                      // optional, per business line
    "ECS": {
      "summary": {"2026-10-26": "One-paragraph brief for the week"},  // or a plain string
      "summary_ai": false,                                             // true adds an AI-WRITTEN tag to the summary
      "coming":  [{"date": "2026-12-18", "title": "Triple witching"}],  // from config/scheduled_items.csv; older files only (the page prefers "scheduled")
      "review":  [{"title": "...", "risk_family": "Strategic", "reason": "why not scored", "snapshot": "2026-10-26"}]
    }
  },

  "risk_families": [                              // optional; DTCC's 12 risk families (see "Risk families" below)
    {"family": "Business Continuity", "short_label": "Business continuity", "display_order": 1, "coverage": "monitored",
     "note": "...", "cards": {"2026-11-02": {"ECS": 1, "FICC": 1}}}   // cards per week and business line
  ],
  "events": [                                     // optional; active register events and the families they inherit
    {"event_id": "EV0006", "snapshot": "2026-11-02", "title": "...", "record_ids": ["ficc-gsd-03"], "card_ids": ["FICC-GSD-03"],
     "risk_families": ["Legal and Regulatory Compliance"], "risk_subfamilies": []}
  ],

  "week_as_of": [                                 // optional; each week's as-of date (its Sunday) and Kalshi snapshot time (null: no Kalshi file)
    {"snapshot": "2026-11-02", "as_of": "2026-11-08", "kalshi_as_of_utc": "2026-11-09T05:00Z"}
  ],
  "scheduled": [                                  // optional; dated items per week (config/scheduled_items.csv), display only
    {"snapshot": "2026-11-02", "as_of": "2026-11-08", "date": "2026-12-18", "title": "Triple witching", "business_lines": ["ECS"],
     "risk_family": "Processing and Operations", "risk_subfamily": null, "related_card_ids": ["ECS-NSCC-03"],
     "days_left": 40, "beyond_12m": false}       // days from the week's as-of date; items before it are dropped
  ],
  "market_odds": [                                // optional; the week's own Kalshi prices for the approved watchlist, display only
    {"snapshot": "2026-11-02", "market_ticker": "KXGOVTSHUTDOWN-26DEC12", "event_title": "...", "market_title": "Yes", "short_title": "...",
     "prob_as_of": 0.36, "prob_7d_before": 0.36, "change_7d_pts": 0.0, "close_time": "2026-12-12T15:00Z", "kalshi_url": "https://kalshi.com/markets/...",
     "as_of_utc": "2026-11-09T05:00Z", "result": "", "settled_at": "",          // outcome fields: never shown on the main page
     "open_interest": 12345, "liquidity_ok": true,
     "risk_family": "Legal and Regulatory Compliance", "risk_subfamily": null, "business_lines": ["All"], "related_card_ids": [],
     "placement": "horizon", "why_it_matters": "...", "approved": "Y", "added_by": "...", "added_on": "2026-11-26",
     "draft": false, "big_move": false}          // "Big move": |change_7d_pts| >= 15 either way, or the probability crossed 50% in the 7 days
  ],

  "headlines": [                                  // optional; analyst-approved "In the headlines" stories per week, display only
    {"snapshot": "2026-11-16", "cluster_id": "HL20261116-1858d8", "story_id": null, "title": "≤ 10 words, analyst wording",
     "why_it_matters": "One sentence.", "top_headline": "...", "outlets": 77, "gdelt_outlets": 180, "heat": 180,
     "peak_day": "2026-11-19", "peak_vs_prior": 6.2, "first_seen": "2026-11-16", "last_seen": "2026-11-22",
     "top_sources": [{"outlet": "Reuters", "headline": "...", "url": "https://...", "date": "2026-11-19", "tier": "major_media"}],
     "sources_count": 77, "all_sources": [ /* one per outlet, same ranking */ ],
     "risk_family": "Cybersecurity and Information Protection", "risk_subfamily": null, "line_tag": "DTCC-wide",
     "related_card_ids": ["XE-CYBER"], "kalshi_ticker": null, "kalshi": null,   // that week's own market_odds price, else null
     "added_by": "...", "added_on": "2026-11-30"}
  ],
  "headline_strip": [                             // optional; what the strip shows per snapshot and Time range
    {"snapshot": "2026-11-16", "range": "30", "window_start": "2026-10-24", "window_end": "2026-11-22",
     "tiles": [{"title": "...", "why_it_matters": "...", "outlets": 80, "gdelt_outlets": 200, "heat": 200,
                "peak_vs_prior": 6.2, "peak_vs_prior_day": "2026-11-19", "date_from": "2026-11-12", "date_to": "2026-11-19",
                "weeks": ["2026-11-09", "2026-11-16"], "cluster_ids": ["..."], "story_id": "...", "risk_family": "...",
                "risk_subfamily": null, "line_tag": "ECS", "related_card_ids": [], "top_sources": [], "sources_count": 0,
                "all_sources": [], "kalshi": null}]}
  ],

  "items": [ /* one record per risk card per snapshot (see below) */ ]
}
```

Weeks without their own Kalshi file (`Capstone_Project/data/kalshi/<week>/`) get no `market_odds`; prices are never borrowed from another week. The watchlist is `Capstone_Project/prediction_markets/config/kalshi_watchlist.csv` (one row per market; `approved` = Y to publish; `python3 Capstone_Project/prediction_markets/watchlist.py check` validates it; `watchlist_todo.py --week <Monday>` lists liquid markets of the same series that are not on it). `export_risk_output.py --kalshi-drafts` also exports unapproved rows, marked `draft`, for review only.

"In the headlines" (`headlines`, `headline_strip`) is display only and never scored. It is built by `Capstone_Project/headlines/` (its own Google News + GDELT pipeline, separate from the card news run; see that folder's README) from `headlines/config/headlines_approved.csv` rows with `approved` = Y, at most 5 per week. Ranges are the page's Time filter keys (`week`, `30`, `90`, `all`). A tile's date is its peak day. N-day ranges keep rows dated within the N days ending at the snapshot's Sunday and never anything later. The same story (same `story_id` or headline overlap) shows once with outlets combined. The validator checks the windows, the ordering by heat, the source ranking, and that every Kalshi price is that week's own.

### One item = one card

Each item belongs to one snapshot. To show week-over-week change, write the same `id` again in the next snapshot. The page then compares the two scores and adds chips like "↑ from 9 (Medium)" or "New this week".

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | string | Stable across weeks for the same risk, e.g. `ecs-volatility` |
| `snapshot` | yes | string | Must match a `snapshots[].id` |
| `business_line` | yes | string | One of: `FICC`, `ECS`, `RDS`, `WIS`, `ITP`, `Asset Services`, `DAS`, `DDA`, `Data Services`, `Consulting`, or `All` for a DTCC-wide card (shown only in the Across DTCC view, never under a line tab) |
| `event_sources` | no | object[] | Register-event sources, one per source: `event_id`, `outlet`, `headline`, `url`, `tier`, `redirect` (a Google News link that could not be resolved). Reviewed events (entered through `promote_reviewed`) take the review sheet's per-source list by `proposal_id`; hand-entered rows split their joined outlet / URL fields (labelled with the domain when the counts differ). Ranked regulator / DTCC / official / issuer filing, then major media, then other; the review sheet's order within a tier; the driving event first; one entry per URL. The page shows the top 3 as "<Outlet> — <headline>" links and the rest under "All sources (N)" |
| `event_signal` | no | object | For event-scored cards: `kind` ("Reviewed event", "Hand-entered event" or "AI-classified event (not reviewed)"), `event_id`, `title`, `effective`, `url` (top-ranked source), `outlets`, `top_outlets`, `more_outlets`, `market_text`. "Signal this week" reads "<kind> EV0015: <title> (effective <date>) · 15 outlets: A, B, C +12 more" with the title linked; `what_happened` holds the same line without links |
| `market_view` | no | object | The card's "What the market expects" box, shown in the card's Details (the card front shows only a "Kalshi · Big move ▲/▼ <pts> ›" chip, the largest move, when a market has `big_move`): a classifier match (prompt v1.7, `market_views_<week>.json`) or, otherwise, up to 3 watchlist markets placed on the card (`agreement` `analyst_mapped`, `factor` 1.0, box only). Never changes the score unless the export runs with `--apply-market-factor` (classifier views on event-scored cards only) |
| `title` | yes | string | Card headline |
| `shock` | yes | int 1–5, or `null` when `status` is `news_not_scanned`, `no_relevant_news` or `data_incomplete` | External score S |
| `vulnerability` | no | int 1–5 or `null` | Internal score V from PQD or a public proxy (`V_tier`). `null` shows "V pending" with no score. Never use 0. |
| `status` | no | string | `scored` (default); `no_relevant_news` (grey "No relevant news found (headline-level scan)" box, sorted last; only in weeks whose snapshot has `news_coverage` `headline_level_ai_screen`); `news_not_scanned` (grey "News not scanned" box, sorted last; only in weeks before the weekly news screen); or `data_incomplete` (grey "Data incomplete" box) |
| `V_tier` | no | string | `pqd` or `public_proxy`, shown next to V |
| `needs_human_signoff` | no | bool | `true` shows a "Pending review" badge |
| `analysis_status` | no | string | `pending_llm`: no narrative step for the week. `pending_review`: an AI draft exists but is not approved, so the text is null and the page shows "Analysis pending review". `template`: fixed non-AI text for cards without a scored shock. `ai_reviewed`: AI-drafted text approved or edited by an analyst |
| `shared_signal` | no | string[] | card_ids of other cards whose S comes from the same signal field (e.g. `sofr_effr_adjusted`); shows "Signal shared with …" |
| `card_id` | no | string | final 16 card id; the validator checks each card/business-line pair against `card_lines.csv` |
| `risk_family` | yes | string | One of DTCC's 12 risk families (exact names): Business Continuity, Cybersecurity and Information Protection, Information Technology, Data Management, Processing and Operations, Clearing and Settlement Financial Risks, Corporate Financial, Model, Legal and Regulatory Compliance, Third Party Risk, Human Capital and People, Strategic. From `card_lines.csv`; display only |
| `risk_subfamily` | no | string or `null` | Clearing and Settlement Financial Risks: Credit, Liquidity or Margin and Collateral; Strategic: AI adoption. The card tag reads "<short label> · <sub-family>" |
| `risk_category_legacy` | no | string | The earlier label (Market, Liquidity, Credit, Regulatory, Operational, Cyber), kept for reference |
| `sub_line` | no | string | e.g. `NSCC`, `GSD`, `NSCC · DTC` |
| `region` | no | string | Default `US` |
| `confidence` | no | string | High / Medium / Low-Medium / Low |
| `updated_at` | no | ISO datetime | Used for "Newest first" sorting and the "updated" stamp |
| `summary_line` | no | string | One line under the card title |
| `what_happened` | no | string | |
| `transmission` | no | object | `{event, mechanism, dtcc_process}` |
| `so_what`, `so_now_what` | no | string, or `null` only when `analysis_status` is `pending_llm` (weeks before the narrative step: grey "Narrative analysis starts from the week of <first week with narratives>." box) or `pending_review` (grey "Analysis pending review" box) | From `Capstone_Project/data/narratives/review_narratives_<week>.csv`. Only approved or edited AI rows that pass `validation/narrative_checks.py` are published: so_what at most 2 sentences / 45 words, so_now_what at most 2 sentences / 40 words, numbers only from the card's input, no banned phrases. Template rows: "No scored shock this week." / "See the transmission chain for what would trigger a score." |
| `front_status` | no | string | Card front layer (what the GM reads first). `ai_reviewed`: reviewed AI front text below; `template`: unscored card, front shows the card name and one fixed line; `pending_review`: a front draft exists but is not approved (front shows the card name and "Summary pending analyst review"); `none`: no front step for the week |
| `front_headline` | no | string or `null` | At most 10 words: what happened plus its consequence for the DTCC process. Shown as the card title; the card name (`title`) then appears only in the detail view. `template`: the card name. `null` unless `ai_reviewed` or `template` |
| `front_what_happened` | no | string or `null` | One sentence, at most 20 words, numbers only from the card's input. `template`: "No market signal or relevant news this week." |
| `front_so_what`, `front_so_now_what` | no | string or `null` | So what: one plain-English sentence, at most 20 words, no percentiles, "V k of 5", series codes or jargon. So now what: one action copied from the card's reviewed playbook (`front_action_id`). Only for `ai_reviewed` |
| `front_chain_short` | no | string[3] or `null` | Three labels of at most 6 words (world event, mechanism, DTCC process) from a reviewed row of `Capstone_Project/data/narratives/card_playbook.csv`. Shown in the detail view only, above the analyst view, with the full chain text below |
| `front_sources_line` | no | string | Short source names built from the record, e.g. "FRED (VIX, SOFR, EFFR) · DTCC quarterly disclosures · MarketWatch" (non-AI). A card with related news labelled `membership/onboarding` also names "DTCC member notices" |
| `front_ai_fields`, `front_review_label` | no | string[], string | On `ai_reviewed` fronts: the AI-drafted front fields and "AI-drafted · analyst-reviewed" (shown as a small footer). `front_reviewer`, `front_decision`, `front_prompt_version`, `front_model` and `playbook_reviewer` record the provenance |
| `time_phased` | no | object | `{now, next, later}` |
| `shock_method` | no | string | `Market indicator` or `Event rubric` |
| `shock_basis`, `vulnerability_basis` | no | string | How each score was built |
| `why_this_line` | no | string | |
| `key_unknowns` | no | string[] | |
| `where_we_stand` | no | string | |
| `shareable_line` | no | string | Has a "Copy line" button |
| `sources` | no | `[{name, url}]` | A `url` of `""` shows plain text |
| `ai_generated_fields` | no | string[] | Field names that get an AI tag, e.g. `summary_line`, `so_what`, `so_now_what`, `shareable_line`. The tag reads `narrative_review_label` when set, otherwise "AI-WRITTEN" |
| `narrative_review_label` | no | string | "AI-written, reviewed by analyst" on `ai_reviewed` items. `narrative_reviewer`, `narrative_decision` (`approve` / `edit`), `narrative_prompt_version` and `narrative_model` record the provenance |
| `review_status` | no | string | e.g. `AI-drafted, analyst-checked` |
| `related_news` | no | `[{title, outlet, url, event_type, proposed_event_id, label?}]` | Headline-level news for this card and week (Amendments D, E and G: market moves on indicator cards, duplicates of recorded events, and new-member notices with `label` "membership/onboarding"). Shown as "Related news · headline-level news, not scored", with the label as a chip; never part of the score |
| `related_news_display` | no | `[{index, top, pinned, published, keyword, priority_outlet, excluded, label, reason}]` | Display order of `related_news` in the detail view (display only; `related_news` itself is unchanged). The first entries with `top: true` (5, or more only if more are pinned) are shown; every item is listed under "Show all N". Ranking, without a model: items the reviewed card front cites are pinned first (`pinned: true`, chip "Cited in the summary": its headline source, then items whose outlet What happened names and whose title shares at least two content words with it); then priority outlet with a card keyword (`Capstone_Project/validation/news_queries.csv`), card keyword only, priority outlet only, neither; newest first within each tier (publication time from the week's committed collection files). Political, crypto, gold, oil, sterling and currency headlines never enter the top, even with a card keyword, unless pinned. Lists: `Capstone_Project/validation/related_news_display.json`; code: `Capstone_Project/validation/related_news_rank.py`. Labelled items (e.g. `membership/onboarding`) are summarised in one line at the top instead |
| `ai_unreviewed_events` | no | string[] | Active register events on this card entered by the news classifier without a human decision (`llm-auto`/`unreviewed`) |
| `ai_review_label` | no | string or `null` | `AI-classified, not reviewed` when such an event affects the card, or when S comes from one (`event_review_label`); shown as a chip on the card and in the detail view |

The page calculates these itself, so the model should not send them:

- severity = `shock × vulnerability`
- level: High 15–25, Medium 8–14, Low 1–7
- change versus the previous week

## Risk families

`risk_family`, `risk_subfamily` and `risk_category_legacy` follow DTCC's risk taxonomy. They are display fields only and never change S, V, severity, status or order.

- `Capstone_Project/results/scoring/v1.3_indicator/config/card_lines.csv` gives each card its family (and sub-family). The export reads the families from this file, not from the weekly scoring records, so earlier weeks show the current labels.
- `Capstone_Project/results/scoring/v1.3_indicator/config/risk_families.csv` (hand-edited) lists the 12 families with `short_label`, `display_order`, `coverage` and a `note`. `coverage` is `monitored` (at least one card), `chain_in_development` (externally observable, no card yet) or `not_externally_monitored` (shown as "Not applicable"; the code is kept). A family with a card must be `monitored`; the export refuses the file otherwise.
- The export writes that table as `risk_families`, adding `cards`: the number of cards per week and business line. Families with sub-families also get `subfamilies` (`name`, `planned`, `cards`); a planned one (Strategic › AI adoption) shows "AI adoption · chain planned" until a card carries it. `events` lists each active register event per week with the cards it is attached to; an event on cards of two families carries both.
- `validate_output.py` rejects a `risk_family` outside the 12 names, a `risk_subfamily` that its family does not allow (Clearing and Settlement Financial Risks: Credit, Liquidity, Margin and Collateral; Strategic: AI adoption), and a family or sub-family that differs from `card_lines.csv`.

## Card front and detail view

- **Card front** (the list), in order: score box with level and change arrow (▲/▼ from the previous score, or NEW); `front_headline` as the title (the card name when there is no reviewed front); chips for risk family, business line and confidence (plus "Pending review" and "AI-classified, not reviewed" when they apply); a "What happened" line; two boxes, "So what" and "So now what"; a sources line; the small footer "AI-drafted · analyst-reviewed" when the front text is reviewed AI text. Unscored cards show the card name and only the line "No market signal or relevant news this week."
- **Unscored cards on the list** (`no_relevant_news`, `news_not_scanned`) are grouped after the scored cards in one collapsed block, "N other cards: no market signal or relevant news this week" (or "news not scanned" in earlier weeks). Expanded, each is one row: card name, business-line chip, confidence chip, V and its tier, and a Details link. With the "No relevant news" or "Not scanned" filter they are shown as full cards. The summary counts are unchanged.
- **Detail view**: the same title, chips and "What happened" line; then the card name and the three `front_chain_short` boxes (the last one highlighted), followed by the full transmission-chain text; then the front "So what" / "So now what" and sources line; then the **Analyst view**: Shock × Vulnerability with the V tier, the signal with its percentile and daily values, the shared-signal note, the detailed narrative (`so_what` / `so_now_what`) with its AI label, how the score was built, confidence, related news, the full sources list and the structured record.
- The export publishes front text only from reviewed rows of `review_front_<week>.csv` (decision `approve` or `edit` with a reviewer), only with an action from a reviewed `card_playbook.csv` row of that card, and only when `validation/card_front_checks.py` passes again against the stored input. Otherwise the front falls back to the card name and the detailed narrative stays in the analyst view.

## What the page controls do

- **Snapshot:** which weekly run to view.
- **Time:**
  - "Selected week" shows only that run.
  - "Last 30 days", "Last 90 days" and "All time" show the latest version of each item within that window, counting back from the selected week. Older items get a "Week of …" chip.
- **Sort:** score high→low (default), score low→high, newest first, oldest first. "Newest" uses `updated_at`. Items with V pending sort last when sorting by score. Unscored cards ("News not scanned", "Data incomplete") always sort last.
- **View:** "By business line | Across DTCC" above the tabs (`#across-dtcc` in the URL). Across DTCC has one section per risk family for the selected week: *Now* = scored cards from every line (cross-entity cards once, DTCC-wide cards as "DTCC-wide"; 2, then "+ N more"), *Ahead* = that family's scheduled items and watchlist markets from any line (big moves first, at most 3). Families are ordered by their highest band; a market with a big move moves the family up one band. Families with nothing sit behind "Show N more families", "Not applicable" ones last and greyed. Strategic shows "AI adoption" as a sub-heading ("chain planned" until a card exists).
- **Summary box** (per line): the coloured counts; "Top this week" (up to 2 highest-severity scored cards; click opens the card); "Watch next" (the nearest scheduled item with days left, and one Kalshi market for the line, big moves first, else the highest probability), then "All N on the horizon ›", which opens and scrolls to the panel below the cards.
- **Filters:** severity and region; then one row of risk-family chips ("<short label> · <cards> · <band>", "All" selected by default). Families without a card in the current view (and planned sub-families such as Strategic › AI adoption) sit behind "+N" with their coverage text ("chain planned", "Not applicable"). A chip sets the family filter; click it again to clear.
- **On the horizon** (below the cards; collapsed by default, open/closed kept for the session): "Scheduled" (next 12 months first, the rest behind "Show all") and "Market-implied (Kalshi)" (watchlist markets placed `horizon` or `both` for this line or all lines; big moves first, then probability; 4, then "Show all"). Each market row shows the short title, family and line tags, probability, 7-day change, close date, a Kalshi link and "→ card" links. Follows the selected week; "as of" is the week's Sunday. Kalshi prices are market-implied probabilities, not a DTCC assessment, and are never used in scoring.
- **Tabs:** all 10 business lines are always shown, each with its item count.
- **Related news:** in the detail view's analyst view: one summary line per label (e.g. "7 new FICC members this week"), the top 5 items by `related_news_display`, and every item under "Show all N". It is not shown on the card front.

## Running locally

Browsers block `fetch()` when the page is opened from disk (`file://`). Serve the folder instead:

```
cd docs && python3 -m http.server 8000
# open http://localhost:8000/
```

## Review page (news review sheets)

`docs/review.html` is the review screen for a week's news review sheet (`Capstone_Project/data/events/review/review_<Monday>.csv`).

1. `python3 docs/data/export_review_queue.py --week <Monday>` writes `docs/data/review_queue_<Monday>.json` (rows with `review_tier` required, date_review or auto: tier, would-be S and severity per card, cards, independent outlets, sources, evidence quotes) and `review_queue_index.json` for the week selector. These files contain unreviewed AI proposals and are git-ignored. For a week completed in parts (runbook section 1b), `--week <Monday> --part 2` exports the supplementary sheet `review_<Monday>_part2.csv` as `review_queue_<Monday>_part2.json`, shown as "Week of <Monday> · part 2"; with no `--week`, every main and supplementary sheet is exported.
2. Sign in. The page uses `docs/data/admin_users.local.json` when it exists (a git-ignored local account; the login says "Local review account"), else `admin_users.json`. Accounts are made with `docs/data/create_admin_user.py`; the check runs in the browser, so this is not real security.
3. Pick the week, approve (keeping or changing the cards) or deny each item, add a note, and tick "Certainty or reach needs a change" when the rubric values are wrong. "Live view" shows approved news on the board; a card scored only from the queue is labelled "Preview — not the published score". In Live view a signed-in analyst also gets **Move to review** on each card: it takes the card off the board and lists it under "Pulled from the board" on the review page, where **Restore to board** (or Undo in History) puts it back.
   **Cards tab** (the default; "News queue" is the second tab). Reviews the week's scored cards from `risk_output.json` before leaders rely on them: the model's S × V next to "Your review" sliders (S, V, risk family), the transmission chain, signal and vulnerability details, and editable So what / So now what. Decide **Approve as is**, **Approve with edits** (needs a reason code) or **Deny** (needs a reason code or comment). Each card also takes Right/Wrong marks on its chain steps, reason codes, a comment and a "training example" checkbox. On the board an edited card shows the analyst's score and text, tagged "Analyst-adjusted" (the weekly scoring run still sets the published score); a denied card is taken off. "Feedback & learning" summarises the week (edits, reason codes, chain steps marked wrong, decision log). **Export decisions** (on this tab) downloads `card_reviews_<Monday>.json`; **Export feedback for model** downloads `risk_horizon_feedback_<Monday>.jsonl` (cards marked as training examples).
   **Sharing (live_sync.js).** Every news decision, card review, pull and restore shows at once in this browser (all open tabs), then is committed in the background to `docs/data/live_decisions.json` when the reviewer pasted a GitHub token at sign-in (a fine-grained token for this repo only, Contents: read and write; it stays in that tab's sessionStorage and is never saved in the repo). Other boards read that file from GitHub Pages every 10 seconds, so they update once Pages republishes, usually within a minute; tabs with a token read it from the API every 5 seconds. The badge next to History shows "Saving to GitHub…", "Saved to GitHub ✓" or why it is not saved yet (it retries). Without a token, changes stay in this browser. `?data=…` (test data) or `?live=off` turns sharing off. To clear the shared board, empty `decisions` and `pulled` in `live_decisions.json` and push.
   **On GitHub Pages** the git-ignored queues are missing, so the page falls back to the published demo week in `docs/data/demo/` (2026-11-02, 17 pending items).
4. "Export decisions" downloads `review_decisions_<Monday>.json` (it also lists cards pulled from the board, under `pulled_from_board`). Apply it with `python -m validation.apply_review_decisions --decisions <file> --sheet data/events/review/review_<Monday>.csv --dry-run` (from `Capstone_Project/`), then again without `--dry-run`. It writes decision (approve, or edit when the cards changed, or reject), reviewer, corrected_card_ids and reviewer_notes; refuses unknown proposal or card ids; never overwrites a decided row without `--force`; and lists the rows to edit by hand in the CSV (certainty / reach). Then run `python -m validation.promote_reviewed --sheet ... --dry-run` as usual.
