"""ILLUSTRATIVE MOCK-UP for a discussion with the DTCC lead: the real Nov 2 export plus three Enterprise-wide cards.

Run (from the repo root):  python3 frontend_demo/make_mock_enterprise.py
Reads docs/data/risk_output.json (never written) and writes docs/data/mock_enterprise_output.json.
The output is git-ignored (never published). Open with docs/index.html?data=mock_enterprise (see frontend_demo/README.md).

- The FICC and ECS items are the real Nov 2 export, unchanged.
- The Enterprise-wide cards follow the draft chains in Capstone_Project/reports/enterprise_chain_hypotheses_v1.csv.
  EW-TP-01 and EW-IT-01 describe invented events. EW-STR-01 is based on a real Federal Register notice (2026-10-13)
  from the collected news. S comes from the event rubric arithmetic (validation/event_scoring.py, v1.2). V is either
  "illustrative" or the PQD own-history percentile (validation/final16_vulnerability.py convention).
  Every card has illustrative = true and confidence Low. No scoring code is called and nothing is scored.
- Coverage for Third Party Risk, Information Technology and Strategic is changed only inside the mock file;
  config/risk_families.csv is not touched. EW-STR-02 (AI adoption) is listed as a planned chain on the Strategic tile.
Standard library only; deterministic for the same inputs.
"""
import copy, csv, json, math
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
REAL = REPO / 'docs' / 'data' / 'risk_output.json'
OUT = REPO / 'docs' / 'data' / 'mock_enterprise_output.json'
CHAINS = REPO / 'Capstone_Project' / 'reports' / 'enterprise_chain_hypotheses_v1.csv'
PQD_19 = REPO / 'Capstone_Project/risk_business_ml/transmission_chain_tests_2026_10_16/data/pqd_additional_fields_normalized.csv'
PQD_17 = REPO / 'Capstone_Project/risk_business_ml/risk_category_expansion/data/pqd_risk_cell_evidence.csv'
WEEK = '2026-11-02'
LINE = 'Enterprise-wide'
TOTAL_TO_S = {6: 5, 5: 4, 4: 3, 3: 2}            # event rubric v1.2 (validation/event_scoring.py)
PQD_2026Q2 = 'https://files.dtcc.com/download/assets/DTCC-PQD-2026Q2.xlsx/b6842b5aa85d11f18303c6529a108655'
PQD_2025Q4 = 'https://files.dtcc.com/download/assets/CPMI-IOSCO+Public+Quantitative+Disclosures+-+Q4+2025+excel/7c70ac18957a11f1ab3f4ec37e043074'
CME_NOTICE = ('https://www.federalregister.gov/documents/2026/10/13/2026-20794/'
              'self-regulatory-organizations-cme-securities-clearing-inc-notice-of-designation-of-longer-period-for')
assert OUT != REAL


def chains():
    with CHAINS.open(encoding='utf-8-sig', newline='') as f:
        return {r['ID']: r for r in csv.DictReader(f)}


def rubric(certainty, reach, timing, why):
    total = certainty + reach + timing
    S = TOTAL_TO_S.get(total, 1)
    return S, f"certainty {certainty} + reach {reach} + timing {timing} = {total} → S {S} (rubric v1.2). {why}"


def v_gsd_concentration():
    """PQD 19.1.3.2 (GSD, average top-5 share of client transactions): latest quarter's own-history percentile -> V."""
    with PQD_19.open(encoding='utf-8', newline='') as f:
        rows = sorted((r['quarter'], float(r['value_as_reported'])) for r in csv.DictReader(f)
                      if r['code'] == '19.1.3.2' and r['entity'] == 'GSD' and r['raw_value'] and r['value_as_reported'])
    quarter, value = rows[-1]
    history = [v for _, v in rows]
    pct = sum(x <= value for x in history) / len(history)
    return max(1, math.ceil(pct * 5)), quarter, value, pct, len(history)


def latest_core_failures():
    """PQD 17.3.1 (DTCC Clearing Agencies): latest reported 'failures / duration' over the trailing 12 months."""
    with PQD_17.open(encoding='utf-8', newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['disclosure'] == '17.3.1' and r['entity'] == 'DTCC Clearing Agencies'
                and ' / ' in r['raw_value']]
    r = max(rows, key=lambda r: r['quarter'])
    n, dur = r['raw_value'].split(' / ')
    h, m, _ = dur.split(':')
    return r['quarter'], int(n), f"{int(h)}h{int(m):02d}m"


def card(c, *, rid, title, sub, family, S, shock_basis, V, V_tier, v_basis, front, chain_short, so_what, so_now_what,
         what, sources, unknowns, run_utc):
    sev = S * V
    return {
        'id': rid, 'record_id': rid, 'card_id': c['ID'], 'snapshot': WEEK, 'week': WEEK, 'business_line': LINE, 'sub_line': sub,
        'region': 'US', 'title': title, 'risk_family': family, 'risk_subfamily': None, 'risk_category_legacy': None,
        'illustrative': True, 'status': 'scored', 'shock': S, 'S': S, 'vulnerability': V, 'V': V, 'V_tier': V_tier,
        'severity': sev, 'show_on_main': sev >= 6, 'needs_human_signoff': False, 'confidence': 'Low', 'updated_at': run_utc,
        'shock_method': 'Event rubric (illustrative)', 'shock_basis': shock_basis, 'vulnerability_basis': v_basis,
        'what_happened': what,
        'transmission': {'event': c['Step 1 · World event'], 'mechanism': c['Step 2 · Mechanism (not tested)'],
                         'dtcc_process': c['Step 3 · Process touched']},
        'transmission_chain_id': c['ID'], 'chain_name': c['Chain name'], 'chain_route': c['Route'],
        'so_what': so_what, 'so_now_what': so_now_what, 'analysis_status': 'illustrative', 'ai_generated_fields': [],
        'front_status': 'illustrative', 'front_headline': front[0], 'front_what_happened': front[1], 'front_so_what': front[2],
        'front_so_now_what': front[3], 'front_ai_fields': [], 'front_review_label': None, 'front_chain_short': chain_short,
        'playbook_reviewer': None, 'front_sources_line': ' · '.join(s['name'] for s in sources),
        'sources': sources, 'key_unknowns': unknowns, 'related_news': [], 'ai_unreviewed_events': [], 'ai_review_label': None,
        'review_status': 'Illustrative mock-up for discussion; not scored by the model'}


def build():
    real = json.loads(REAL.read_text(encoding='utf-8'))
    ch = chains()
    run_utc = next(i['updated_at'] for i in real['items'] if i['snapshot'] == WEEK)
    q17, n17, d17 = latest_core_failures()
    v_ops_basis = (f"Illustrative V = 3. PQD 17.2.1 (core system availability) has not been reported since 2023 Q1, so V is not "
                   f"computed; latest PQD 17.3.1 ({q17[:4]} Q{q17[-1]}, trailing 12 months): {n17} core-system failure"
                   f"{'' if n17 == 1 else 's'}, {d17}. Shared systems, not line-specific.")
    vg, qg, valg, pctg, ng = v_gsd_concentration()
    v_gsd_basis = (f"PQD 19.1.3.2 (GSD): top-5 members' average share of client transactions {valg:.2f}% in {qg[:4]} Q{qg[-1]}; "
                   f"{round(pctg * 100)}th percentile of its own {ng} quarters → V {vg}. Provisional: only {ng} quarters reported.")
    ops_unknowns = lambda cid: [ch[cid]['Key unknowns'], 'Invented event for discussion; no real source', 'Chain not yet tested (status Low)']

    S1, b1 = rubric(1, 1, 2, 'Certainty 1: the provider confirms the outage, but the broker-dealer impact has a single source; '
                             'reach 1: a group of large members; timing 2: this week.')
    S2, b2 = rubric(1, 0, 2, 'Certainty 1: a proposed rule change under SEC review (the Oct 13 notice extends the review period); '
                             'reach 0: one competitor, no participant named as moving activity; timing 2: notice within 4 weeks.')
    S3, b3 = rubric(1, 1, 2, 'Certainty 1: the exchange confirms the halt, but the late trade reports to NSCC have a single source; '
                             'reach 1: NSCC equity processing; timing 2: this week.')
    assert (S1, S2, S3) == (3, 2, 3)

    tp = card(ch['EW-TP-01'], rid='ew-tp-01', title='Critical vendor or cloud outage', sub='NSCC · DTC · FICC',
              family='Third Party Risk', S=S1, shock_basis=b1, V=3, V_tier='illustrative', v_basis=v_ops_basis,
              front=('Cloud outage delays broker post-trade instructions to DTCC',
                     "A major cloud provider's US-East region was down 6 hours, disrupting several large broker-dealers' post-trade systems.",
                     'Member instructions and payments could reach DTCC late, pushing cutoffs and delaying settlement across NSCC, DTC and FICC.',
                     'Verify with operations whether affected members sent late instructions or asked for extended cutoffs.'),
              chain_short=['Major cloud region outage', 'Members send instructions late', 'DTCC cutoffs and settlement timing'],
              what=("Invented example: a major cloud provider's US-East region had a 6-hour outage that disrupted several large "
                    "broker-dealers' post-trade systems."),
              so_what=('A shared provider outage hits many members at once, so instructions, confirmations and payments can reach '
                       'DTCC late. Cutoffs may be extended and settlement can complete late across NSCC, DTC and FICC.'),
              so_now_what=('Verify with operations whether any affected members sent late instructions or asked for extended cutoffs. '
                           'Prepare a short note for client teams if delays appear.'),
              sources=[{'name': 'Illustrative example (invented event, no source)', 'url': ''},
                       {'name': f'DTCC CPMI-IOSCO public quantitative disclosure, {q17[:4]} Q{q17[-1]} (17.3.1)', 'url': PQD_2025Q4}],
              unknowns=ops_unknowns('EW-TP-01'), run_utc=run_utc)

    st = card(ch['EW-STR-01'], rid='ew-str-01', title='Competing clearing services', sub='FICC GSD', family='Strategic',
              S=S2, shock_basis=b2, V=vg, V_tier='pqd', v_basis=v_gsd_basis,
              front=('SEC extends review of CME cross-margin clearing proposal',
                     "On Oct 13 the SEC extended its review of CME Securities Clearing's proposed cross-margin arrangement with Chicago Mercantile Exchange.",
                     'If approved, cross-margining could draw Treasury clearing to CME, slowing FICC GSD membership and volume growth.',
                     'Monitor the SEC decision on the filing and track FICC GSD volume around it.'),
              chain_short=['Competitor clearing service approved or launched', 'Activity may clear elsewhere', 'FICC GSD membership and volume'],
              what=("Federal Register, 2026-10-13: the SEC designated a longer period for Commission action on CME Securities Clearing "
                    "Inc.'s proposed rule change to adopt a cross-margin arrangement with Chicago Mercantile Exchange Inc."),
              so_what=('Approval would give participants another Treasury clearing route ahead of the clearing mandate. If its pricing '
                       'or margin offsets attract customers, some activity may clear elsewhere and FICC GSD growth could slow.'),
              so_now_what=('Monitor the SEC decision on the filing and record its stage. Track FICC GSD average daily volume in the '
                           'quarters around the decision.'),
              sources=[{'name': 'Federal Register (2026-20794): CME Securities Clearing Inc. notice', 'url': CME_NOTICE},
                       {'name': f'DTCC CPMI-IOSCO public quantitative disclosure, {qg[:4]} Q{qg[-1]} (19.1.3.2)', 'url': PQD_2026Q2}],
              unknowns=[ch['EW-STR-01']['Key unknowns'], 'Real notice; the S and the card are illustrative', 'Chain not yet tested'],
              run_utc=run_utc)

    it = card(ch['EW-IT-01'], rid='ew-it-01', title='Market-infrastructure technology failure', sub='NSCC · DTC · FICC',
              family='Information Technology', S=S3, shock_basis=b3, V=3, V_tier='illustrative', v_basis=v_ops_basis,
              front=('Exchange system fault delays trade reports to NSCC',
                     'A non-malicious internal system fault halted a major US exchange for about 2 hours; trade reports reached NSCC late.',
                     'Late trade input can force NSCC to extend cutoffs or rerun cycles, delaying end-of-day processing and settlement.',
                     'Verify whether NSCC extended any cutoffs and whether member trade submissions are back to normal.'),
              chain_short=['Exchange halt from system fault', 'Trades reach NSCC late', 'NSCC end-of-day processing and settlement'],
              what=('Invented example: a major US exchange halted trading for about 2 hours because of an internal system fault '
                    '(non-malicious, not a cyberattack), and trade reports reached NSCC late.'),
              so_what=('When a linked venue stops, trades reach NSCC late, so cutoffs may be extended or cycles rerun by hand. '
                       'End-of-day processing load and settlement delays rise.'),
              so_now_what=('Verify whether NSCC extended any cutoffs this week. Escalate to operations if member trade submissions '
                           'are still late the next day.'),
              sources=[{'name': 'Illustrative example (invented event, no source)', 'url': ''},
                       {'name': f'DTCC CPMI-IOSCO public quantitative disclosure, {q17[:4]} Q{q17[-1]} (17.3.1)', 'url': PQD_2025Q4}],
              unknowns=ops_unknowns('EW-IT-01'), run_utc=run_utc)
    mock_items = [tp, st, it]

    out = {k: copy.deepcopy(v) for k, v in real.items()}
    out['mock'] = True
    out['model_version'] = real.get('model_version', '') + ' + illustrative Enterprise-wide mock-up'
    out['snapshots'] = [s for s in real['snapshots'] if s['id'] == WEEK]
    out['items'] = [i for i in real['items'] if i['snapshot'] == WEEK] + mock_items
    out['events'] = [e for e in real.get('events', []) if e['snapshot'] == WEEK]
    for k in ('week_as_of', 'scheduled', 'market_odds'):          # horizon tables (display only): the mock week's rows only
        if k in out:
            out[k] = [r for r in out[k] if r.get('snapshot') == WEEK]
    for entry in out['lines'].values():
        if isinstance(entry.get('summary'), dict):
            entry['summary'] = {w: t for w, t in entry['summary'].items() if w == WEEK}
    out['lines'][LINE] = {'review': [], 'summary': {WEEK: f"{sum(i['show_on_main'] for i in mock_items)} of {len(mock_items)} "
                                                          "illustrative cards at severity ≥ 6. Invented examples for discussion, not real data."}}
    mock_families = {'Third Party Risk', 'Information Technology', 'Strategic'}
    for f in out['risk_families']:
        n = {}
        for i in out['items']:
            if i['risk_family'] == f['family']:
                n[i['business_line']] = n.get(i['business_line'], 0) + 1
        f['cards'] = {WEEK: dict(sorted(n.items()))}
        if f['family'] in mock_families:
            f['coverage'] = 'monitored'                     # mock file only; config/risk_families.csv is unchanged
        if f['family'] == 'Strategic':
            f['planned_chains'] = [{'chain_id': 'EW-STR-02', 'label': 'AI adoption', 'name': ch['EW-STR-02']['Chain name']}]
    return out


def main():
    data = build()
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f"{OUT}: {len(data['items'])} items ({sum(1 for i in data['items'] if i.get('illustrative'))} illustrative), week {WEEK}")


if __name__ == '__main__':
    main()
