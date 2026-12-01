#!/usr/bin/env python3
"""Build docs/data/risk_output.json from the scoring v1.3-indicator weekly files.

Usage (from the repo root):  python3 docs/data/export_risk_output.py [--week 2026-10-19 --week 2026-10-26 --week 2026-11-02]
Then check it:               python3 docs/data/validate_output.py docs/data/risk_output.json

Standard library only. Every text field is a fixed template filled with numbers, ids, dates and URLs from the
scoring records, the chain registry and the source manifests; no prose is generated. All v1.3 record fields are
kept on each item as extra fields. so_what and so_now_what are reserved for future AI text: they are null, with
analysis_status = "pending_llm"; no placeholder text is written into the data. Output is deterministic for the same inputs.
Narratives (so_what / so_now_what) come only from Capstone_Project/data/narratives/review_narratives_<week>.csv:
- AI rows with decision approve or edit (and a reviewer) are published, the edit text when given, after the checks of
  validation/narrative_checks.py pass again against the stored input (input_sha256 must match); they get
  analysis_status "ai_reviewed", ai_generated_fields ["so_what", "so_now_what"] and narrative_review_label
  "AI-written, reviewed by analyst";
- template rows (non-scored records) publish their fixed text with analysis_status "template" and no AI label;
- anything else (no decision, reject, failed checks) stays null with analysis_status "pending_review".
Weeks without a narrative sheet keep analysis_status "pending_llm".
Card front layer (front_* fields; display only) comes from Capstone_Project/data/narratives/review_front_<week>.csv and
card_playbook.csv:
- a scored record publishes headline, what happened, so what and one playbook action only when its front row has decision
  approve or edit with a reviewer, its card's playbook row is reviewed the same way, and validation/card_front_checks.py
  publication checks pass again against the stored input (input_sha256 must match); so_now_what is the reviewed playbook
  text of the chosen (or corrected) action_id. front_status "ai_reviewed", label "AI-drafted · analyst-reviewed";
- unscored records get fixed, non-AI text: the card name and "No market signal or relevant news this week." (front_status "template");
- anything else: front_status "pending_review" (or "none" for weeks without a front sheet), front text null; the page then
  shows the card name and the detailed narrative stays in the analyst view.
front_chain_short (detail view) comes only from reviewed playbook rows; front_sources_line is built from the record (non-AI),
and names "DTCC member notices" when the card has related news labelled membership/onboarding.
related_news_display (display only) is the detail view's order of related_news: one entry per item with top (the first
5 shown), pinned (cited by the reviewed card front: its headline source and items whose outlet What happened names;
always at the top), publication date, the matching card keyword, priority outlet, exclusion and a reason; see
validation/related_news_rank.py and validation/related_news_display.json. related_news itself is passed through unchanged.
related_news (Amendment D4/E3) is passed through from the scoring records; ai_unreviewed_events lists the active register events
on the card that are AI-classified and not reviewed (Amendment C1), whether or not they set S.
Risk families (display only; they never change S, V, severity, status or order): risk_family, risk_subfamily and
risk_category_legacy come from config/card_lines.csv (DTCC's 12-family taxonomy), not from the scoring records, so weeks
scored before the relabel show the current labels. The top-level risk_families table is config/risk_families.csv plus the
card count per week and business line; events lists each active register event per week with the families of the cards
it is attached to (an event on cards of two families carries both).
market_view (display; prediction markets) comes from Capstone_Project/data/market_views/market_views_<week>.json, written by
Capstone_Project/prediction_markets/attach_market_views.py from news-classifier prompt v1.7 tags: what Kalshi expects for the
event, whether it agrees with the article, and a factor in [0.75, 1.25]. The factor changes nothing unless --apply-market-factor
is given; then, for event-scored cards only, shock_adjusted = min(5, shock x factor) is added and the page uses it.
Prediction markets, display only (never used in scoring): market_odds joins each snapshot week's own Kalshi candidate file
(Capstone_Project/data/kalshi/<week>/kalshi_candidates.csv, else kalshi_candidates_committed.csv; weeks without one get
nothing, prices are never borrowed from another week) to prediction_markets/config/kalshi_watchlist.csv (approved == Y;
--kalshi-drafts adds the others, marked draft). big_move ("Big move") = |change_7d_pts| >= 15 or the probability crossed 50% in the 7
days. result / settled_at are exported for the "expected vs happened" review and never shown on the main page. Cards
without a classifier market_view get a box from the watchlist (placement card / both, at most 3 markets, highest open
interest first; agreement analyst_mapped, factor 1.0, box only). When a classifier view exists too, the box lists the
watchlist rows first, then the classifier rows (at most 3, one row per market_ticker) and keeps the classifier's fields. scheduled lists config/scheduled_items.csv per week,
from that week's as-of date (its Sunday): days_left, items dated before it dropped, beyond_12m when more than 12
months out; lines.<line>.coming is the same file. week_as_of gives each week's as-of date and Kalshi snapshot time.
Cards whose business_line is All (DTCC-wide) are exported as usual but get no business-line tab or line summary.
In the headlines (display only; never used in scoring): headlines lists the analyst-approved stories per snapshot week
(Capstone_Project/headlines/config/headlines_approved.csv, approved == Y, validated by headlines/approvals.py) with their
heat from data/headlines/<week>/ (outlets, GDELT domains, peak day, peak vs prior week) and the week's own Kalshi price for
the row's ticker; headline_strip is the top 5 per snapshot and time range, same story merged; see headlines/headlines_export.py.
Register events (display only): event_sources lists each source of the card's active events (reviewed events from the
review sheet's per-source list by proposal_id; hand-entered rows from their joined fields), ranked by source tier, one per
URL, a resolved publisher URL preferred over a Google News redirect; event_signal and what_happened say "Reviewed event"
or "Hand-entered event" with the top outlets and no raw URLs; shock_method names the reviewed or hand-entered register.
"""
import argparse, csv, hashlib, importlib.util, json, re, runpy, urllib.parse
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CP = REPO / 'Capstone_Project'
V13 = CP / 'results' / 'scoring' / 'v1.3_indicator'
CARD_REGISTRY = CP / 'risk_business_ml' / 'final16_quarterly_vulnerability_2026_10_27' / 'config' / 'card_registry.json'
FINAL16_CONFIG = CP / 'risk_business_ml' / 'final16_quarterly_vulnerability_2026_10_27' / 'src' / 'config.py'
CHAIN_REGISTRY = CP / 'risk_business_ml' / 'new_reference_chain_tests_2026_10_21' / 'chain_registry_v3_with_test_status.json'
PQD_MANIFEST = CP / 'risk_business_ml' / 'event_vulnerability_tests_2026_10_06' / 'source_manifest.json'
OUT = REPO / 'docs' / 'data' / 'risk_output.json'
NARRATIVES = CP / 'data' / 'narratives'
MARKET_VIEWS = CP / 'data' / 'market_views'
_spec = importlib.util.spec_from_file_location('narrative_checks', CP / 'validation' / 'narrative_checks.py')
NC = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(NC)          # standard library only
_fspec = importlib.util.spec_from_file_location('card_front_checks', CP / 'validation' / 'card_front_checks.py')
FC = importlib.util.module_from_spec(_fspec); _fspec.loader.exec_module(FC)       # standard library only
_rspec = importlib.util.spec_from_file_location('related_news_rank', CP / 'validation' / 'related_news_rank.py')
RN = importlib.util.module_from_spec(_rspec); _rspec.loader.exec_module(RN)       # standard library only, display order
_wspec = importlib.util.spec_from_file_location('kalshi_watchlist', CP / 'prediction_markets' / 'watchlist.py')
WLM = importlib.util.module_from_spec(_wspec); _wspec.loader.exec_module(WLM)     # standard library only, no network
_hspec = importlib.util.spec_from_file_location('headlines_export', CP / 'headlines' / 'headlines_export.py')
HLX = importlib.util.module_from_spec(_hspec); _hspec.loader.exec_module(HLX)     # "In the headlines" strip; display only
WEEKS = ['2026-10-19', '2026-10-26', '2026-11-02', '2026-11-09', '2026-11-16', '2026-11-23']
AI_UNREVIEWED_LABEL = 'AI-classified, not reviewed'
CARD_LINES = V13 / 'config' / 'card_lines.csv'
RISK_FAMILIES = V13 / 'config' / 'risk_families.csv'
# DTCC risk taxonomy: the 12 family names, and the families with sub-families
FAMILY_NAMES = ['Business Continuity', 'Cybersecurity and Information Protection', 'Information Technology', 'Data Management',
                'Processing and Operations', 'Clearing and Settlement Financial Risks', 'Corporate Financial', 'Model',
                'Legal and Regulatory Compliance', 'Third Party Risk', 'Human Capital and People', 'Strategic']
SUBFAMILIES = {'Clearing and Settlement Financial Risks': ['Credit', 'Liquidity', 'Margin and Collateral'],
               'Strategic': ['AI adoption']}
PLANNED_SUBFAMILIES = {'Strategic': ['AI adoption']}     # shown as "<sub-family> · chain planned" while no card carries it
COVERAGE_VALUES = ('monitored', 'chain_in_development', 'not_externally_monitored')

# Real calendar dates only (hand-edited): config/scheduled_items.csv -> lines.*.coming and the per-week scheduled table.
SCHEDULED_ITEMS = V13 / 'config' / 'scheduled_items.csv'
ALL_LINES = 'All'                      # business_line of DTCC-wide cards / items: Across DTCC view only, never a line tab
BOX_MAX = 3                            # markets per card box

# Fixed templates per v1.2 signal field: (label, unit, number format)
SIGNAL_TEXT = {
    'ust10_abs_change': ('Weekly peak absolute daily change in the 10-year Treasury yield', ' bp', '{:.0f}'),
    'sofr_effr_adjusted': ('Weekly peak SOFR–EFFR spread (quarter-end adjusted)', ' bp', '{:.0f}'),
    'baa_widen20': ('Weekly peak 20-day widening of the Baa–10-year Treasury spread', ' bp', '{:.0f}'),
    'vix_jump': ('Weekly peak VIX relative to its 20-day average', '×', '{:.2f}'),
    'mbs_spread_abs_wchg': ('Weekly change in the 30-year mortgage rate minus 10-year Treasury spread', ' bp', '{:.0f}'),
    'consolidated_shares': ('Weekly peak US consolidated equity volume relative to the median of the prior 52 weekly peaks', '×', '{:.2f}'),
}
SERIES_SOURCE = {
    'CBOE_CONSOLIDATED': ('Cboe U.S. equities market volume history', 'https://www.cboe.com/us/equities/market_statistics/historical_market_volume/'),
}
SIGNAL_SERIES = {'ust10_abs_change': ['DGS10'], 'sofr_effr_adjusted': ['SOFR', 'EFFR'], 'baa_widen20': ['BAA10Y'],
                 'vix_jump': ['VIXCLS'], 'mbs_spread_abs_wchg': ['MORTGAGE30US', 'DGS10'], 'consolidated_shares': ['CBOE_CONSOLIDATED']}
SHOCK_METHOD = {'market': 'Market indicator', 'event_manual': 'Event rubric ({register})',
                'market+event_manual': 'Market indicator and event rubric ({register}, equal)'}
# Register events: provenance wording and per-source lists (display only)
REGISTER = CP / 'data' / 'events' / 'event_register.csv'
REVIEW_DIR = CP / 'data' / 'events' / 'review'
WEEKLY_DIR = CP / 'data' / 'events' / 'weekly'
TIER_RANK = {'regulator': 0, 'dtcc': 0, 'official': 0, 'issuer_filing': 0, 'major_media': 1, 'other': 2}
EVENT_KIND = {'reviewed': ('Reviewed event', 'reviewed register'), 'hand': ('Hand-entered event', 'hand-entered register'),
              'llm': ('AI-classified event (not reviewed)', 'AI-classified register, not reviewed')}
TOP_SOURCES = 3
FRONT_OUTLETS = 2                      # card-front sources line: "<top 2 outlets> +<N-2> more · <other data sources>"
FR_PREFIX = re.compile(r"^\s*Self-Regulatory Organizations;\s*[^;]+;\s*", re.I)   # Federal Register SRO notice titles
TIER_TEXT = {'pqd': 'DTCC public quantitative disclosure (PQD)', 'public_proxy': 'public proxy series, not DTCC data'}
NOT_SCORED = {
    'news_not_scanned': 'Not scored: no market indicator for this card and no active hand-entered event; news is not yet scanned.',
    'data_incomplete': 'Not scored: market data for this week is incomplete ({reason}).',
    'no_relevant_news': ('Not scored: no market indicator for this card and no active register event; '
                         'the weekly headline-level news screen found no relevant news.'),        # Amendment F
}


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def market_text(sig):
    label, unit, fmt = SIGNAL_TEXT[sig['name']]
    if str(sig.get('method') or '').startswith('floor'):
        return f"{label} {fmt.format(sig['value'])}{unit}: at or below zero, so S = 1 (floor rule)"
    return f"{label} {fmt.format(sig['value'])}{unit}, {ordinal(round(sig['percentile'] * 100))} percentile of {sig['prior_weeks']} prior weeks"


def _host(u):
    return (urllib.parse.urlparse(u or '').hostname or '').removeprefix('www.')


def load_register_meta(path=REGISTER):
    """event_id -> register provenance (entered_by, review_status, proposal_id)."""
    with Path(path).open(encoding='utf-8', newline='') as f:
        return {r['event_id']: {k: (r.get(k) or '').strip() for k in ('entered_by', 'review_status', 'proposal_id')}
                for r in csv.DictReader(f)}


def load_proposal_sources(review_dir=REVIEW_DIR):
    """proposal_id -> the review sheet's per-source list (outlet, headline, url, source_tier), from the row that was decided
    (approve / edit; an edit with corrected_sources uses those, as promote_reviewed does); else the first sheet listing it."""
    found = {}
    for p in sorted(Path(review_dir).glob('review_*.csv')):
        with p.open(encoding='utf-8', newline='') as f:
            for r in csv.DictReader(f):
                pid, d = r.get('proposed_event_id', ''), (r.get('decision') or '').strip().lower()
                try:
                    src = json.loads(r['corrected_sources']) if d == 'edit' and (r.get('corrected_sources') or '').strip() else json.loads(r.get('sources') or '[]')
                except ValueError:
                    continue
                if pid and (pid not in found or (d in ('approve', 'edit') and not found[pid][0])):
                    found[pid] = (d in ('approve', 'edit'), src)
    return {pid: src for pid, (_, src) in found.items()}


def load_publisher_urls(weekly_dir=WEEKLY_DIR):
    """Google News redirect -> resolved publisher URL, where a weekly run stored one (inputs/google/google_news.csv)."""
    out = {}
    for p in Path(weekly_dir).glob('*/*/inputs/google/google_news.csv'):
        with p.open(encoding='utf-8', newline='') as f:
            for r in csv.DictReader(f):
                if (r.get('publisher_url') or '').startswith(('https://', 'http://')) and r.get('google_link'):
                    out[r['google_link']] = r['publisher_url']
    return out


def event_kind(e, meta):
    """reviewed: entered through promote_reviewed by a reviewer; hand: manual register row; llm: AI-classified, not reviewed."""
    m = meta.get(e['event_id'], {})
    if m.get('entered_by') == 'llm-auto':
        return 'llm'
    return 'reviewed' if m.get('review_status') == 'reviewed' and m.get('proposal_id') else 'hand'


def event_sources(e, meta, proposals, publisher):
    """Ranked per-source list for one register event: regulator / dtcc / official / issuer filing first, then major media,
    then other; within a tier the review sheet's order; one entry per URL. Reviewed rows read the review sheet's list;
    hand-entered rows split the joined outlet / URL fields (each link labelled with its domain when the counts differ)."""
    pid = meta.get(e['event_id'], {}).get('proposal_id')
    if pid and pid in proposals:
        raw = [{'outlet': (s.get('outlet') or '').strip() or _host(s.get('url')), 'headline': FR_PREFIX.sub('', (s.get('headline') or '').strip()),
                'url': s.get('url') or '', 'tier': s.get('source_tier') or ''} for s in proposals[pid]]
    else:
        urls = list(e.get('source_urls') or [])
        outlets = [o.strip() for o in (e.get('outlet') or '').split(';') if o.strip()]
        raw = [{'outlet': outlets[k] if len(outlets) == len(urls) else _host(u), 'headline': '', 'url': u,
                'tier': e.get('source_tier') or ''} for k, u in enumerate(urls)]
    out, seen = [], set()
    for _, s in sorted(enumerate(raw), key=lambda x: (TIER_RANK.get(x[1]['tier'], 2), x[0])):
        url = publisher.get(s['url'], s['url'])
        if not url.startswith(('https://', 'http://')) or url in seen:
            continue
        seen.add(url)
        out.append({'event_id': e['event_id'], 'outlet': s['outlet'], 'headline': s['headline'], 'url': url, 'tier': s['tier'],
                    'redirect': _host(url) == 'news.google.com'})
    return out


def _fmt_day(iso_date):
    try:
        return date.fromisoformat(str(iso_date)[:10]).strftime('%b %-d, %Y')
    except ValueError:
        return str(iso_date)


def short_front_sources(line, ev_sig, driving):
    """Card-front sources line (display only): the driving event's joined outlet string becomes
    "<top 2 outlets> +<N-2> more"; the other data sources stay, in order, and an outlet named twice is shown once."""
    joined = (driving or {}).get('outlet') or ''
    if not line or not ev_sig or not ev_sig.get('all_outlets') or ';' not in joined:
        return line
    outlets = ev_sig['all_outlets']
    short = ', '.join(outlets[:FRONT_OUTLETS]) + (f" +{len(outlets) - FRONT_OUTLETS} more" if len(outlets) > FRONT_OUTLETS else '')
    out = []
    for part in line.split(' · '):
        part = short if part == joined else part
        if part in outlets[:FRONT_OUTLETS] or part in out:    # already named in the short form, or a repeat
            continue
        out.append(part)
    return ' · '.join(out)


def event_signal(e, srcs, kind):
    """Structured "Signal this week" line for the driving event (the page links the title to the top-ranked source)."""
    outlets = list(dict.fromkeys(s['outlet'] for s in srcs if s['outlet']))
    return {'kind': EVENT_KIND[kind][0], 'event_id': e['event_id'], 'title': e['title'], 'effective': e['effect_date'],
            'url': srcs[0]['url'] if srcs else '', 'outlets': len(outlets), 'top_outlets': outlets[:TOP_SOURCES],
            'more_outlets': max(0, len(outlets) - TOP_SOURCES), 'all_outlets': outlets}


def event_text(sig):
    """Plain text of the event line, no URLs: '<kind> EV0015: <title> (effective <date>) · 15 outlets: A, B, C +12 more'."""
    text = f"{sig['kind']} {sig['event_id']}: {sig['title']} (effective {_fmt_day(sig['effective'])})"
    if sig['outlets']:
        text += (f" · {sig['outlets']} outlet{'s' if sig['outlets'] != 1 else ''}: {', '.join(sig['top_outlets'])}"
                 + (f" +{sig['more_outlets']} more" if sig['more_outlets'] else ''))
    return text


def rubric_text(e):
    return (f"Event {e['event_id']}: certainty {e['certainty']} + reach {e['reach']} + timing {e['timing']} "
            f"= {e['certainty'] + e['reach'] + e['timing']} → S {e['S']} (rubric v1.2)")


def driving_event(r):
    ids = r['event_manual']['driving_event_ids']
    return next((e for e in r['event_manual']['events'] if ids and e['event_id'] == ids[0]), None)


def texts(r, ev_sig=None):
    """(what_happened, shock_basis) from fixed templates; ev_sig is the driving event's event_signal()."""
    if r['status'] != 'scored':
        t = NOT_SCORED[r['status']].format(reason=r.get('status_reason') or '')
        return t, t
    e, sig = driving_event(r), r['signal']
    if r['S_source'] == 'market':
        return market_text(sig), market_text(sig)
    if r['S_source'] == 'market+event_manual':
        return f"{market_text(sig)}; {event_text(ev_sig)}", f"{market_text(sig)}; {rubric_text(e)}"
    suffix = ' (market data incomplete this week)' if r.get('status_reason') == 'market_data_incomplete' else ''
    return event_text(ev_sig) + suffix, rubric_text(e) + suffix


def transmission(r, cards, chains):
    """Chain steps: the chain that set S, else the card's first component chain on this business line."""
    cc = r['chain_confidence']
    cid = cc['chain_id'] if cc.get('rule') in ('signal_chain', 'driving_event_chain') else None
    if not cid:
        comps = cards[r['card_id']]['component_ids']
        cid = next((c for c in comps if c.split('-')[0] == r['business_line']), comps[0])
    c = chains[cid]
    return cid, {'event': c['world_event']['EN'], 'mechanism': c['mechanism']['EN'], 'dtcc_process': c['dtcc_process']['EN']}


def sources(r, proxy, pqd_urls):
    out = []
    for mc in r['market_chains']:
        for s in SIGNAL_SERIES[mc['field']]:
            name, url = SERIES_SOURCE.get(s, (f'FRED: {s}', f'https://fred.stlouisfed.org/series/{s}'))
            out.append({'name': name, 'url': url})
    # register-event sources are listed separately, one per source (event_sources)
    if r['V_tier'] == 'pqd':
        period = r['V_quarter'][:4] + ' Q' + r['V_quarter'][-1]
        out.append({'name': f'DTCC CPMI-IOSCO public quantitative disclosure, {period}', 'url': pqd_urls.get(period, '')})
    elif r['V_tier'] == 'public_proxy' and r['card_id'] in proxy:
        out.append({'name': proxy[r['card_id']]['source'], 'url': proxy[r['card_id']]['source_url']})
    seen, uniq = set(), []
    for s in out:                                  # one entry per URL (first name wins)
        if s['url'] not in seen:
            seen.add(s['url']); uniq.append(s)
    return uniq


def review_status(r):
    e = driving_event(r)
    if r['needs_human_signoff']:
        return 'Pending human sign-off'
    if e and e.get('signed_off_by') and r['S_source'] in ('event_manual', 'market+event_manual'):
        return f"Event {e['event_id']} signed off by {e['signed_off_by']}"
    return None


def ai_unreviewed_events(r):
    """Amendment C1: active register events on this card entered by llm-auto or still unreviewed."""
    return [e['event_id'] for e in r['event_manual']['events']
            if e.get('entered_by') == 'llm-auto' or e.get('review_status') == 'unreviewed']


def load_risk_families(path=RISK_FAMILIES):
    """config/risk_families.csv (hand-edited) -> rows in display_order. Refuses a table that is not DTCC's 12 families."""
    with Path(path).open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    errors = []
    names = [r['family'] for r in rows]
    if sorted(names) != sorted(FAMILY_NAMES):
        errors.append(f'families must be exactly the 12 DTCC names (missing {sorted(set(FAMILY_NAMES) - set(names))}, '
                      f'unknown {sorted(set(names) - set(FAMILY_NAMES))})')
    for r in rows:
        if r['coverage'] not in COVERAGE_VALUES:
            errors.append(f"{r['family']}: coverage {r['coverage']!r} is not one of {COVERAGE_VALUES}")
        if not (r['short_label'] or '').strip():
            errors.append(f"{r['family']}: short_label is empty")
        try:
            r['display_order'] = int(r['display_order'])
        except ValueError:
            errors.append(f"{r['family']}: display_order {r['display_order']!r} is not a whole number")
    if not errors and len({r['display_order'] for r in rows}) < len(rows):
        errors.append('display_order values must be distinct')
    if errors:
        raise ValueError(f'{path}: ' + '; '.join(errors))
    return sorted(({'family': r['family'], 'short_label': r['short_label'].strip(), 'display_order': r['display_order'],
                    'coverage': r['coverage'], 'note': (r.get('note') or '').strip()} for r in rows), key=lambda r: r['display_order'])


def load_card_families(path=CARD_LINES):
    """card_id -> {risk_family, risk_subfamily, risk_category_legacy} from config/card_lines.csv (one value per card)."""
    out, errors = {}, []
    with Path(path).open(encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            fam, sub = (r.get('risk_family') or '').strip(), (r.get('risk_subfamily') or '').strip()
            if fam not in FAMILY_NAMES:
                errors.append(f"{r['card_id']}: risk_family {fam!r} is not one of the 12 DTCC families")
            elif sub and sub not in SUBFAMILIES.get(fam, []):
                errors.append(f"{r['card_id']}: risk_subfamily {sub!r} is not allowed for {fam}")
            entry = {'risk_family': fam, 'risk_subfamily': sub or None, 'risk_category_legacy': (r.get('risk_category_legacy') or '').strip() or None}
            if out.setdefault(r['card_id'], entry) != entry:
                errors.append(f"{r['card_id']}: family fields differ between its rows")
    if errors:
        raise ValueError(f'{path}: ' + '; '.join(errors))
    return out


def _counts(items, weeks, keep):
    """{week: {business_line: number of records}} for the items keep() selects (every week listed, empty when none)."""
    out = {}
    for w in sorted(weeks):
        per_line = {}
        for i in items:
            if i['snapshot'] == w and keep(i):
                per_line[i['business_line']] = per_line.get(i['business_line'], 0) + 1
        out[w] = dict(sorted(per_line.items()))
    return out


def family_table(families, items, weeks):
    """risk_families.csv rows plus cards[week][business_line] = number of cards (records) of that family; families with
    sub-families also list them with their own counts (a planned one shows "chain planned" until a card carries it)."""
    out = []
    for fam in families:
        name = fam['family']
        entry = {**fam, 'cards': _counts(items, weeks, lambda i: i['risk_family'] == name)}
        if name in SUBFAMILIES:
            entry['subfamilies'] = [{'name': s, 'planned': s in PLANNED_SUBFAMILIES.get(name, []),
                                     'cards': _counts(items, weeks, lambda i, s=s: i['risk_family'] == name and i['risk_subfamily'] == s)}
                                    for s in SUBFAMILIES[name]]
        out.append(entry)
    return out


def event_table(items, order):
    """One entry per active register event and week: the cards it is attached to and their families (all of them)."""
    events = {}
    for i in items:
        for e in i['event_manual']['events']:
            ev = events.setdefault((i['snapshot'], e['event_id']), {'event_id': e['event_id'], 'snapshot': i['snapshot'], 'title': e.get('title'),
                                                                   'record_ids': [], 'card_ids': [], 'families': set(), 'subfamilies': set()})
            ev['record_ids'].append(i['id'])
            if i['card_id'] not in ev['card_ids']:
                ev['card_ids'].append(i['card_id'])
            ev['families'].add(i['risk_family'])
            if i['risk_subfamily']:
                ev['subfamilies'].add(i['risk_subfamily'])
    return [{**{k: v for k, v in ev.items() if k not in ('families', 'subfamilies')},
             'risk_families': sorted(ev['families'], key=order.get), 'risk_subfamilies': sorted(ev['subfamilies'])}
            for _, ev in sorted(events.items())]


def load_narratives(week, folder=None):
    """record_id -> review-sheet row, or None when the week has no narrative sheet."""
    path = (folder or NARRATIVES) / f'review_narratives_{week}.csv'
    if not path.exists():
        return None
    with path.open(encoding='utf-8', newline='') as f:
        return {row['record_id']: row for row in csv.DictReader(f)}


def narrative_fields(record_id, row):
    """Published narrative fields for one item (see the module docstring)."""
    if row is None:
        return {'so_what': None, 'so_now_what': None, 'analysis_status': 'pending_review'}
    if row['generated_by'] == 'template':
        return {'so_what': NC.TEMPLATE_SO_WHAT, 'so_now_what': NC.TEMPLATE_SO_NOW_WHAT, 'analysis_status': 'template',
                'narrative_source': 'template'}
    decision = (row.get('decision') or '').strip().lower()
    reviewer = (row.get('reviewer') or '').strip()
    if decision in ('approve', 'edit') and reviewer:
        pick = lambda k: (row.get('corrected_' + k) or '').strip() if decision == 'edit' and (row.get('corrected_' + k) or '').strip() else row[k]
        so_what, so_now_what = pick('so_what'), pick('so_now_what')
        path = CP / row['input_file']
        record_input = NC.load_input(path, record_id) if path.exists() else None
        digest = hashlib.sha256(json.dumps(record_input, sort_keys=True, ensure_ascii=False).encode()).hexdigest() if record_input else None
        if record_input is not None and digest == row['input_sha256'] and not NC.check(so_what, so_now_what, record_input):
            return {'so_what': so_what, 'so_now_what': so_now_what, 'analysis_status': 'ai_reviewed',
                    'ai_generated_fields': ['so_what', 'so_now_what'], 'narrative_review_label': NC.REVIEW_LABEL,
                    'narrative_reviewer': reviewer, 'narrative_decision': decision, 'narrative_prompt_version': row.get('prompt_version'),
                    'narrative_model': row.get('model')}
    return {'so_what': None, 'so_now_what': None, 'analysis_status': 'pending_review'}


def load_front(week, folder=None):
    """record_id -> front review-sheet row, or None when the week has no front sheet."""
    path = (folder or NARRATIVES) / f'review_front_{week}.csv'
    if not path.exists():
        return None
    with path.open(encoding='utf-8', newline='') as f:
        return {row['record_id']: row for row in csv.DictReader(f)}


def load_playbook(folder=None):
    """card_id -> reviewed playbook ({chain_short, actions, reviewer, decision}); unreviewed or failing rows are left out."""
    path = (folder or NARRATIVES) / 'card_playbook.csv'
    if not path.exists():
        return {}
    with path.open(encoding='utf-8', newline='') as f:
        rows = {row['card_id']: FC.effective_playbook(row) for row in csv.DictReader(f)}
    return {k: v for k, v in rows.items() if v}


def front_fields(r, rows, playbook):
    """front_* fields for one item (see the module docstring). rows: the week's front sheet, or None."""
    pb = playbook.get(r['card_id'])
    out = {'front_status': 'none', 'front_headline': None, 'front_what_happened': None, 'front_so_what': None,
           'front_so_now_what': None, 'front_action_id': None, 'front_ai_fields': [], 'front_review_label': None,
           'front_chain_short': pb['chain_short'] if pb else None, 'playbook_reviewer': pb['reviewer'] if pb else None,
           'front_sources_line': FC.sources_line(r, SIGNAL_SERIES)}
    if rows is None:
        return out
    if r['status'] != 'scored':
        out.update(front_status='template', front_headline=r['title'], front_what_happened=FC.TEMPLATE_WHAT_HAPPENED[r['status']])
        return out
    out['front_status'] = 'pending_review'
    row = rows.get(r['record_id'])
    if row is None or not row.get('input_file'):
        return out
    path = CP / row['input_file']
    record_input = NC.load_input(path, r['record_id']) if path.exists() else None
    digest = hashlib.sha256(json.dumps(record_input, sort_keys=True, ensure_ascii=False).encode()).hexdigest() if record_input else None
    front = FC.effective_front(row, pb, record_input) if digest == row.get('input_sha256') else None
    if front is None:
        return out
    out.update(front_status='ai_reviewed', front_headline=front['headline'], front_what_happened=front['what_happened'],
               front_so_what=front['so_what_front'], front_so_now_what=front['so_now_what_front'], front_action_id=front['action_id'],
               front_ai_fields=['front_headline', 'front_what_happened', 'front_so_what', 'front_so_now_what'],
               front_review_label=FC.FRONT_REVIEW_LABEL, front_reviewer=front['reviewer'], front_decision=front['decision'],
               front_prompt_version=row.get('prompt_version'), front_model=row.get('model'),
               front_sources_line=FC.sources_line(r, SIGNAL_SERIES, FC.headline_outlet(record_input, front['headline_source'])),
               _cited_news=FC.cited_news(r.get('related_news') or [], record_input, front['headline_source'], front['what_happened']))
    return out


def card_event_sources(r, meta, proposals, publisher):
    """(ranked sources of every active event on the card, driving event first, one per URL; the driving event's signal)."""
    d = driving_event(r)
    events = sorted(r['event_manual']['events'], key=lambda e: e is not d)
    out, seen, sig = [], set(), None
    for e in events:
        srcs = event_sources(e, meta, proposals, publisher)
        if e is d:
            sig = event_signal(e, srcs, event_kind(e, meta))
        for s in srcs:
            if s['url'] not in seen:
                seen.add(s['url']); out.append(s)
    return out, sig


def item(r, run_utc, cards, chains, proxy, pqd_urls, narratives=None, front_rows=None, playbook=None, news_rank=None, families=None,
         provenance=None):
    meta, proposals, publisher = provenance or ({}, {}, {})
    ev_sources, ev_sig = card_event_sources(r, meta, proposals, publisher)
    what, basis = texts(r, ev_sig)
    tchain, tr = transmission(r, cards, chains)
    it = dict(r)                                   # every v1.3 field is kept
    fam = (families or {}).get(r['card_id']) or {'risk_family': r['risk_family'], 'risk_subfamily': None, 'risk_category_legacy': None}
    it.update({
        'id': r['record_id'], 'snapshot': r['week'], 'business_line': r['business_line'], 'sub_line': r['sub_line'],
        'region': r['region'], **fam, 'title': r['title'],
        'shock': r['S'], 'vulnerability': r['V'], 'confidence': r['chain_confidence']['level'], 'updated_at': run_utc,
        'what_happened': what, 'shock_basis': basis,
        'vulnerability_basis': (f"{r['V_driver']}; {r['V_quarter']}; {TIER_TEXT.get(r['V_tier'], r['V_tier'])}"
                                if r['V'] is not None else (r.get('V_null_reason') or '')),
        'transmission': tr, 'transmission_chain_id': tchain,
        'sources': sources(r, proxy, pqd_urls), 'event_sources': ev_sources, 'ai_generated_fields': [],
        'so_what': None, 'so_now_what': None, 'analysis_status': 'pending_llm',   # slots reserved for the LLM step
        'related_news': r.get('related_news') or [], 'ai_unreviewed_events': ai_unreviewed_events(r)})
    # display label: also when an unreviewed AI event is active on the card without setting S (event_review_label is kept as scored)
    it['ai_review_label'] = AI_UNREVIEWED_LABEL if (it['ai_unreviewed_events'] or r.get('event_review_label')) else None
    if narratives is not None:                     # this week has a narrative review sheet
        it.update(narrative_fields(r['record_id'], narratives.get(r['record_id'])))
    front = front_fields(r, front_rows, playbook or {})
    front['front_sources_line'] = short_front_sources(front.get('front_sources_line'), ev_sig, driving_event(r))
    cited = front.pop('_cited_news', [])            # items the reviewed card front cites: pinned at the top of related news
    it.update(front)
    if news_rank is not None:                      # display order of related_news (top 5 + "Show all")
        it['related_news_display'] = news_rank(r, cited)
    if r['S_source']:
        d = driving_event(r)
        it['shock_method'] = SHOCK_METHOD[r['S_source']].format(register=EVENT_KIND[event_kind(d, meta)][1] if d else '')
    if ev_sig and r['status'] == 'scored' and 'event' in (r['S_source'] or ''):
        it['event_signal'] = {**{k: v for k, v in ev_sig.items() if k != 'all_outlets'},
                              'market_text': market_text(r['signal']) if r['S_source'] == 'market+event_manual' else None}
    rs = review_status(r)
    if rs:
        it['review_status'] = rs
    return it


def load_market_views(week, folder=None):
    """{card_id: view} for one week, or {} when the prediction-market step has not run for that week."""
    path = (folder or MARKET_VIEWS) / f'market_views_{week}.json'
    return json.loads(path.read_text(encoding='utf-8')).get('cards', {}) if path.exists() else {}


def attach_market_view(it, view, apply_factor=False):
    """Display box always; the shock changes only when apply_factor is set and the card's shock comes from an event."""
    if not view:
        return it
    v = dict(view, applied=False)
    if apply_factor and it.get('shock') is not None and 'event' in (it.get('S_source') or '') and v.get('factor', 1) != 1:
        it['shock_adjusted'] = round(min(5.0, it['shock'] * v['factor']), 1)
        v['applied'] = True
    it['market_view'] = v
    return it


def _split(v):
    return [x.strip() for x in (v or '').split('|') if x.strip()]


def load_scheduled(path=SCHEDULED_ITEMS, card_ids=None):
    """config/scheduled_items.csv -> rows in file order. Refuses unknown families, sub-families, lines or cards."""
    with Path(path).open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    out, errors = [], []
    for n, r in enumerate(rows, start=2):
        lines, fam, sub = _split(r.get('business_lines')), (r.get('risk_family') or '').strip(), (r.get('risk_subfamily') or '').strip()
        try:
            date.fromisoformat(r.get('date') or '')
        except ValueError:
            errors.append(f"line {n}: date {r.get('date')!r} is not YYYY-MM-DD")
        if not (r.get('title') or '').strip():
            errors.append(f'line {n}: title is empty')
        if lines != [ALL_LINES] and (not lines or any(x not in WLM.LINES for x in lines)):
            errors.append(f"line {n}: business_lines {r.get('business_lines')!r} must be All or a |-list of dashboard lines")
        if fam not in FAMILY_NAMES:
            errors.append(f'line {n}: risk_family {fam!r} is not one of the 12 DTCC families')
        elif sub and sub not in SUBFAMILIES.get(fam, []):
            errors.append(f'line {n}: risk_subfamily {sub!r} is not allowed for {fam}')
        unknown = [c for c in _split(r.get('related_card_ids')) if card_ids is not None and c not in card_ids]
        if unknown:
            errors.append(f'line {n}: unknown related_card_ids {unknown}')
        out.append({'date': r['date'], 'title': (r.get('title') or '').strip(), 'business_lines': lines, 'risk_family': fam,
                    'risk_subfamily': sub or None, 'related_card_ids': _split(r.get('related_card_ids'))})
    if errors:
        raise ValueError(f'{path}: ' + '; '.join(errors))
    return out


def coming_by_line(scheduled):
    """lines.<line>.coming = [{date, title}] in file order (items for All lines have no tab)."""
    out = {}
    for s in scheduled:
        for line in s['business_lines']:
            if line != ALL_LINES:
                out.setdefault(line, []).append({'date': s['date'], 'title': s['title']})
    return out


def week_as_of(week):
    """The as-of date of a dashboard week: its Sunday (Kalshi prices are the Sunday close, US Eastern)."""
    return date.fromisoformat(week) + timedelta(days=6)


def _plus_12_months(d):
    try:
        return d.replace(year=d.year + 1)
    except ValueError:                 # Feb 29
        return d.replace(year=d.year + 1, day=28)


def scheduled_table(scheduled, weeks):
    """Per week: the scheduled items on or after that week's as-of date, days_left counted from it, beyond_12m when the
    date is more than 12 months out. Items dated before the as-of date are dropped."""
    out = []
    for w in sorted(weeks):
        as_of = week_as_of(w)
        for s in sorted(scheduled, key=lambda s: s['date']):
            d = date.fromisoformat(s['date'])
            if d >= as_of:
                out.append({'snapshot': w, 'as_of': as_of.isoformat(), **s, 'days_left': (d - as_of).days,
                            'beyond_12m': d > _plus_12_months(as_of)})
    return out


def short_title(event_title, market_title):
    """Event plus outcome, e.g. "Fed decision in Dec 2026? · Hike 25bps" (a plain Yes market keeps the event only)."""
    e, m = (event_title or '').strip(), (market_title or '').strip()
    return e if not m or m.lower() == 'yes' else f'{e} · {m}'


def _num(v):
    x = WLM.to_float(v)
    return None if x is None else (int(x) if x.is_integer() and abs(x) >= 1 else x)


def market_odds_table(weeks, drafts=False, root=None, watchlist_path=None, card_ids=None):
    """(market_odds rows, {week: as_of_utc}) from each week's own Kalshi candidate file joined to the watchlist (approved
    Y; with drafts also the others, marked draft). Weeks without a file get nothing: prices are never borrowed."""
    watch = WLM.load(watchlist_path or WLM.WATCHLIST)
    errs = WLM.errors(watch, card_ids)
    if errs:
        raise ValueError(f'{watchlist_path or WLM.WATCHLIST}: ' + '; '.join(errs))
    use = [r for r in watch if r['approved'] == 'Y' or drafts]
    rows, as_of = [], {}
    for w in sorted(weeks):
        path = WLM.candidates_path(w, root or WLM.KALSHI_DIR)
        if path is None:
            continue
        cand = WLM.read_rows(path)
        if cand:
            as_of[w] = cand[0].get('as_of_utc', '')
        by_ticker = {r['market_ticker']: r for r in cand}
        for wr in use:
            c = by_ticker.get(wr['market_ticker'])
            if c is None:
                continue
            rows.append({'snapshot': w, 'market_ticker': wr['market_ticker'], 'event_title': c.get('event_title', ''),
                         'market_title': c.get('market_title', ''), 'short_title': short_title(c.get('event_title'), c.get('market_title')),
                         'prob_as_of': WLM.to_float(c.get('prob_as_of')), 'prob_7d_before': WLM.to_float(c.get('prob_7d_before')),
                         'change_7d_pts': WLM.to_float(c.get('change_7d_pts')), 'close_time': c.get('close_time', ''),
                         'kalshi_url': c.get('kalshi_url', ''), 'as_of_utc': c.get('as_of_utc', ''),
                         'result': c.get('result', ''), 'settled_at': c.get('settled_at', ''),        # outcome: never shown on the main page
                         'open_interest': _num(c.get('open_interest')), 'liquidity_ok': c.get('liquidity_ok') == 'Y',
                         'risk_family': wr['risk_family'], 'risk_subfamily': wr['risk_subfamily'] or None,
                         'business_lines': _split(wr['business_lines']), 'related_card_ids': _split(wr['related_card_ids']),
                         'placement': wr['placement'], 'why_it_matters': wr['why_it_matters'], 'approved': wr['approved'],
                         'added_by': wr['added_by'], 'added_on': wr['added_on'], 'draft': wr['approved'] != 'Y',
                         'big_move': WLM.big_move(c.get('prob_as_of'), c.get('prob_7d_before'), c.get('change_7d_pts'))})
    return rows, as_of


def watchlist_views(odds):
    """{(week, card_id): market_view} for the card boxes: watchlist markets placed on the card (card / both), at most 3,
    highest open interest first, in the prediction-market box format. Box only: factor 1.0, agreement analyst_mapped."""
    views = {}
    for w in sorted({r['snapshot'] for r in odds}):
        placed = [r for r in odds if r['snapshot'] == w and r['placement'] in ('card', 'both') and r['prob_as_of'] is not None]
        for cid in sorted({c for r in placed for c in r['related_card_ids']}):
            mine = sorted((r for r in placed if cid in r['related_card_ids']), key=lambda r: (-(r['open_interest'] or 0), r['market_ticker']))[:BOX_MAX]
            rows = [{'question': r['short_title'], 'event_ticker': r['market_ticker'].rsplit('-', 1)[0], 'markets': [r['market_ticker']],
                     'market_ticker': r['market_ticker'], 'p_yes': round(r['prob_as_of'], 3), 'p_no': round(1 - r['prob_as_of'], 3),
                     'p_yes_week_ago': None if r['prob_7d_before'] is None else round(r['prob_7d_before'], 3),
                     'change_pp': r['change_7d_pts'], 'resolves': r['close_time'][:10], 'url': r['kalshi_url'],
                     'liquidity_ok': r['liquidity_ok'], 'big_move': r['big_move'], 'draft': r['draft']} for r in mine]
            first = rows[0]
            views[(w, cid)] = {'ok': True, 'topic': 'watchlist', 'lean': None, 'match': 'analyst', 'as_of': mine[0]['as_of_utc'],
                               'agreement': 'analyst_mapped', 'p_article_side': None, 'factor': 1.0, 'applied': False, 'rows': rows,
                               **{k: first[k] for k in ('question', 'p_yes', 'p_no', 'p_yes_week_ago', 'change_pp', 'resolves', 'url')}}
    return views


ROW_FIELDS = ('question', 'p_yes', 'p_no', 'p_yes_week_ago', 'change_pp', 'resolves', 'url')


def _box_rows(view):
    return list(view.get('rows') or [{k: view[k] for k in ROW_FIELDS if k in view}])


def _row_key(r):
    return r.get('market_ticker') or (r.get('markets') or [None])[0] or r.get('question')


def merge_views(classifier, mapped):
    """One box per card. Both present: the watchlist (analyst-mapped) rows first, then the classifier rows, at most 3,
    de-duplicated by market_ticker. The classifier view's own fields (agreement, a proposed factor) are kept;
    analyst_rows says how many leading rows are analyst-mapped. Only one present: that view unchanged."""
    if not (classifier and classifier.get('ok')):
        return mapped or classifier
    if not mapped:
        return classifier
    rows, seen = [], set()
    for r in _box_rows(mapped) + _box_rows(classifier):
        k = _row_key(r)
        if k in seen:
            continue
        seen.add(k); rows.append(r)
        if len(rows) == BOX_MAX:
            break
    n = sum(1 for r in rows if any(_row_key(r) == _row_key(m) for m in _box_rows(mapped)))
    return {**classifier, 'rows': rows, 'analyst_rows': n, **{k: rows[0].get(k) for k in ROW_FIELDS}}


def summary(items):
    scored = [i for i in items if i['status'] == 'scored']
    main = sum(1 for i in scored if i['show_on_main'])
    ns = sum(1 for i in items if i['status'] == 'news_not_scanned')
    nr = sum(1 for i in items if i['status'] == 'no_relevant_news')
    di = sum(1 for i in items if i['status'] == 'data_incomplete')
    s = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"
    text = f"{main} of {s(len(scored), 'scored card')} at severity ≥ 6"
    if ns or not nr:                               # weeks before the news run keep their original wording
        text += f"; {s(ns, 'card')} not yet scanned for news"
    if nr:
        text += f"; {s(nr, 'card')} with no relevant news found (headline-level scan)"
    return text + (f"; {s(di, 'card')} with incomplete market data." if di else '.')


def iso(run_utc):
    return run_utc[:-1] + ':00Z' if len(run_utc) == 17 and run_utc.endswith('Z') else run_utc


def build(weeks, narratives_dir=None, market_views_dir=None, apply_market_factor=False, kalshi_drafts=False, kalshi_dir=None,
          watchlist_path=None, headlines_approved=None, headlines_dir=None):
    docs = [json.loads((V13 / f'weekly_scores_v1.3_{w}.json').read_text()) for w in weeks]
    cards = {c['card_id']: c for c in json.loads(CARD_REGISTRY.read_text())}
    chains = {c['chain_id']: c for c in json.loads(CHAIN_REGISTRY.read_text())['chains']}
    proxy = runpy.run_path(str(FINAL16_CONFIG))['PUBLIC_PROXY']
    pqd_urls = {m['reporting_period']: (m.get('source_urls') or [''])[0]
                for m in json.loads(PQD_MANIFEST.read_text()) if m.get('document_kind') == 'public_quantitative_disclosure'}
    narratives = {d['week']: load_narratives(d['week'], narratives_dir) for d in docs}
    fronts = {d['week']: load_front(d['week'], narratives_dir) for d in docs}
    playbook = load_playbook(narratives_dir)
    rn_config, rn_keywords = RN.load_config(), RN.card_keywords()
    rn_dates = {d['week']: RN.week_dates(d['week']) for d in docs}
    ranker = lambda week: lambda r, cited: RN.rank(r.get('related_news') or [], rn_keywords.get(r['card_id'], []), rn_dates[week], rn_config, cited)
    families, card_families = load_risk_families(), load_card_families()
    missing = sorted({r['card_id'] for d in docs for r in d['records']} - set(card_families))
    if missing:
        raise ValueError(f'{CARD_LINES}: no risk_family for {missing}')
    coverage = {f['family']: f['coverage'] for f in families}
    wrong = sorted({f"{cid} ({v['risk_family']}: {coverage[v['risk_family']]})" for cid, v in card_families.items()
                    if coverage[v['risk_family']] != 'monitored'})
    if wrong:
        raise ValueError(f'{RISK_FAMILIES}: a family with a card must have coverage monitored: {wrong}')
    provenance = (load_register_meta(), load_proposal_sources(), load_publisher_urls())
    items = [item(r, iso(d['run_utc']), cards, chains, proxy, pqd_urls, narratives[d['week']], fronts[d['week']], playbook, ranker(d['week']),
                  card_families, provenance)
             for d in docs for r in d['records']]
    card_ids = {cid for cid in card_families}
    scheduled = load_scheduled(card_ids=card_ids)
    coming = coming_by_line(scheduled)
    odds, kalshi_as_of = market_odds_table(weeks, kalshi_drafts, kalshi_dir, watchlist_path, card_ids)
    mapped = watchlist_views(odds)
    headlines, headline_strip = HLX.export(weeks, odds, card_ids, headlines_approved, headlines_dir, watchlist_path)
    views = {d['week']: load_market_views(d['week'], market_views_dir) for d in docs}
    for it in items:                               # prediction-market box (display; factor applied only on request)
        view = merge_views(views[it['snapshot']].get(it.get('card_id')), mapped.get((it['snapshot'], it.get('card_id'))))
        attach_market_view(it, view, apply_market_factor)
    lines = {}
    for line in sorted(({i['business_line'] for i in items} - {ALL_LINES}) | set(coming)):
        entry = {'review': []}
        mine = [i for i in items if i['business_line'] == line]
        if mine:
            entry['summary'] = {w: summary([i for i in mine if i['snapshot'] == w]) for w in weeks}
        if line in coming:
            entry['coming'] = coming[line]
        lines[line] = entry
    label = lambda w: 'Week of ' + date.fromisoformat(w).strftime('%b %-d, %Y')
    latest = max(docs, key=lambda d: d['week'])                       # spec metadata of the latest scored week
    by_week = {d['week']: d for d in docs}
    return {
        'schema_version': '1.0', 'generated_at': max(iso(d['run_utc']) for d in docs), 'model_version': 'v1.3-indicator',
        'sample': False, 'news_coverage': latest.get('news_coverage', 'manual_register_only'),   # latest week (Amendment F1)
        'spec': latest['spec'], 'spec_status': latest['spec_status'].replace('**', ''), 'spec_amendments': latest.get('spec_amendments', []),
        'source_files': [{'file': str((V13 / f'weekly_scores_v1.3_{w}.json').relative_to(REPO)),
                          'sha256': hashlib.sha256((V13 / f'weekly_scores_v1.3_{w}.json').read_bytes()).hexdigest()} for w in weeks],
        'snapshots': [{'id': w, 'date': w, 'label': label(w), 'news_coverage': by_week[w].get('news_coverage', 'manual_register_only')}
                      for w in sorted(weeks, reverse=True)],
        'lines': lines,
        'risk_families': family_table(families, items, weeks),                       # display only (coverage strip, filter)
        'events': event_table(items, {f['family']: f['display_order'] for f in families}),
        'week_as_of': [{'snapshot': w, 'as_of': week_as_of(w).isoformat(), 'kalshi_as_of_utc': kalshi_as_of.get(w)} for w in sorted(weeks, reverse=True)],
        'scheduled': scheduled_table(scheduled, weeks),                               # display only ("On the horizon", Across DTCC)
        'market_odds': odds,                                                          # display only; never used in scoring
        'headlines': headlines,                                                       # display only; never used in scoring
        'headline_strip': headline_strip,                                             # display only ("In the headlines")
        'items': items}


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--week', action='append', help='Monday, YYYY-MM-DD (repeatable); default: ' + ', '.join(WEEKS))
    p.add_argument('--out', type=Path, default=OUT)
    p.add_argument('--narratives-dir', type=Path, help='folder with the review sheets and card_playbook.csv (default: '
                   'Capstone_Project/data/narratives; for local tests only)')
    p.add_argument('--market-views-dir', type=Path, help='folder with market_views_<week>.json (default: Capstone_Project/data/market_views)')
    p.add_argument('--apply-market-factor', action='store_true',
                   help='apply the reviewed prediction-market factor to event-scored shocks (adds shock_adjusted); off by default')
    p.add_argument('--kalshi-drafts', action='store_true',
                   help='also export watchlist rows that are not approved yet, marked draft (for review; not for publishing)')
    a = p.parse_args()
    data = build(a.week or WEEKS, a.narratives_dir, a.market_views_dir, a.apply_market_factor, a.kalshi_drafts)
    a.out.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f"{a.out}: {len(data['items'])} items, {len(data['snapshots'])} snapshots")


if __name__ == '__main__':
    main()
