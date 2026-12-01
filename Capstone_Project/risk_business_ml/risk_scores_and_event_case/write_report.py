from pathlib import Path
import json
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
summary = json.loads((HERE / 'scoring_summary.json').read_text())
weights = pd.read_csv(HERE / 'monitoring_weights.csv')
drivers = pd.read_csv(HERE / 'risk_driver_scores_history.csv')
totals = pd.read_csv(HERE / 'financial_monitoring_indices_history.csv').set_index('quarter')
policy = pd.read_csv(HERE / 'policy_activity_context.csv')
coverage = pd.read_csv(HERE / 'taxonomy_score_coverage.csv', keep_default_na=False)
event = json.loads((HERE / 'event_case_2020_03.json').read_text())
urls = event['sources']

def table(headers, rows):
    return '\n'.join(['| ' + ' | '.join(headers) + ' |', '| ' + ' | '.join(['---'] * len(headers)) + ' |'] +
                     ['| ' + ' | '.join(str(v) for v in row) + ' |' for row in rows])

def driver_table(q):
    return table(['External risk dimension', 'Raw signal', 'External stress percentile (0–100)', 'FICC Contribution points', 'NSCC Contribution points', 'DTC Contribution points'],
        [[r.risk_label_zh,
          f'{r.raw_value:+.2f}%' if r.risk_feature == 'vix_change_pct' else
          f'{r.raw_value:+.2f} percentage points' if r.risk_feature == 'rate_change_pp' else
          f'{r.raw_value:+.6f} index points' if r.risk_feature == 'credit_change_index' else f'{r.raw_value:.0f} basis points',
          f'{r.external_pressure_percentile_0_100:.1f}', f'{r.FICC_contribution_points:.1f}',
          f'{r.NSCC_contribution_points:.1f}', f'{r.DTC_contribution_points:.1f}']
         for r in drivers[drivers.quarter == q].itertuples()])

overview = table(['Scoring scope', '2026Q2', '2020Q1 event window', 'Interpretation scope'], [
    ['FICC', f'{totals.loc["2026Q2", "FICC_financial_monitoring_index"]:.1f}', f'{totals.loc["2020Q1", "FICC_financial_monitoring_index"]:.1f}', 'FICC legal entity: four external financial stress monitors'],
    ['ECS related proxy', f'{totals.loc["2026Q2", "ECS_related_proxy_index"]:.1f}', f'{totals.loc["2020Q1", "ECS_related_proxy_index"]:.1f}', 'the larger of the NSCC and DTC legal-entity monitoring indices'],
    ['NSCC', f'{totals.loc["2026Q2", "NSCC_financial_monitoring_index"]:.1f}', f'{totals.loc["2020Q1", "NSCC_financial_monitoring_index"]:.1f}', 'includes business outside ECS; cannot be treated as standalone ECS financials'],
    ['DTC', f'{totals.loc["2026Q2", "DTC_financial_monitoring_index"]:.1f}', f'{totals.loc["2020Q1", "DTC_financial_monitoring_index"]:.1f}', 'includes asset services and other business outside ECS'],
])
weight_table = table(['Risk dimension', 'FICC weight', 'NSCC weight', 'DTC weight'],
    [[label] + [f'{weights[(weights.entity == e) & (weights.risk_feature == f)].weight.iloc[0] * 100:.1f}%' for e in ['FICC','NSCC','DTC']]
     for f, label in drivers[['risk_feature','risk_label_zh']].drop_duplicates().itertuples(index=False, name=None)])
coverage_rows = []
for r in coverage.itertuples():
    ficc = '50.4(partial proxy)' if r.taxonomy_family == 'Clearing and Settlement Financial Risks' else 'N/A'
    ecs = '43.4(related proxy)' if r.taxonomy_family == 'Clearing and Settlement Financial Risks' else 'N/A'
    coverage_rows.append([r.label_zh, ficc, ecs, r.reason])
policy_rows = []
for _, r in policy.iterrows():
    policy_rows.append(['Regulatory announcements' if r.risk_feature == 'fed_regulatory_announcements' else 'Monetary policy announcements',
                        int(r['2026Q2_count']), int(r['2020Q1_count']),
                        f'{r.FICC_max_absolute_spearman:.3f}', f'{r.NSCC_max_absolute_spearman:.3f}',
                        f'{r.DTC_max_absolute_spearman:.3f}', 'N/A: count is not risk severity'])
policy_table = table(['External activity proxy', '2026Q2 count', '2020Q1 count', 'FICC Max association strength', 'NSCC Max association strength', 'DTC Max association strength', 'Risk score'], policy_rows)

chain_rows = [
    ['1. External event', 'Pandemic shock and rising cash demand; investors adjusted or sold assets.', 'The pandemic and market turmoil are observed facts; the motives of specific institutions cannot be generalized.', urls['fed_event']],
    ['2. Market risk signal', 'Liquidity in Treasury and agency MBS markets deteriorated and repriced; the local quarterly average VIX rose 123.26%.', 'Federal Reserve reviews support market dysfunction; quarterly values come from existing public series. A quarterly change does not equal the direction every day.', urls['fed_event']],
    ['3A. Into FICC/GSD', 'Member cash Treasury and repo activity entered GSD clearing; clearing volume, position risk and management work increased.', 'DTCC confirms FICC daily Treasury clearing volume exceeded USD 6 trillion in March 2020, about 43% above the usual daily average. This cannot be read as net exposure, loss or the full-quarter daily average.', urls['ficc_event']],
    ['4A. FICC Risk mechanism', 'Trading and price moves affect guaranteed exposure and margin management; members need to prepare funds and eligible collateral. If a member cannot perform, the CCP must handle its positions.', 'This is the transmission mechanism; specific member margin, default probability or a FICC shortfall cannot be inferred from VIX or the funding spread. Treasury futures margin cannot be treated as FICC cash Treasury margin.', urls['ficc_event']],
    ['5A. FICC Actual outcome', 'High stress entered clearing workload and risk management, but processing and settlement stayed orderly.', 'DTCC states that it ceased to act for one member at the time, with no adverse market impact and no losses allocated to other members. This does not mean that no risk existed.', urls['ficc_event']],
    ['3B. Into ECS/NSCC', 'Changes in equity, ETF and other prices and unsettled positions entered NSCC net clearing and trade guarantee.', 'This is the NSCC business mechanism; this case did not obtain standalone ECS daily exposure or margin increases for March 2020.', urls['nscc_annual']],
    ['4B. ECS Risk mechanism', 'NSCC adjusts margin based on unsettled portfolio risk; member cash and securities delivery needs continue into DTC settlement.', 'NSCC 2020 annual report confirms intraday calculation and the mechanism for additional margin when needed. DTC delays, failures or losses are only conditional consequences, with no direct quantified evidence in this case.', urls['nscc_annual']],
    ['5B. ECS Confirmable outcome', 'Risk management and collateral preparation are the steps to monitor closely; this must not be written up as a member default that occurred.', 'NSCC annual report states: in 2020 and 2019 there were no participant defaults on the guarantee obligations described in Note 15. A full-year figure cannot replace the March settlement fail rate, nor be extended to zero DTC incidents.', urls['nscc_annual']],
]
pd.DataFrame(chain_rows, columns=['stage_zh','transmission_zh','evidence_limit_zh','source_url']).to_csv(HERE / 'event_transmission_chain.csv', index=False)
chain_table = table(['Transmission stage', 'What happened or may happen', 'Evidence and limits'], [[a,b,c] for a,b,c,_ in chain_rows])

business = pd.read_csv(ROOT / 'data/business_quarterly_financials.csv')
business_rows = [[r.entity, f'{r.revenue_usd / 1e6:.2f}', f'{r.operating_margin_pct:.2f}%']
                 for r in business[(business.quarter == '2020Q1') & business.entity.isin(['FICC','NSCC','DTC'])].sort_values('entity').itertuples()]

report = f'''# FICC and ECS risk monitoring table and historical event transmission case

Prepared: 2026-10-05. Latest business quarter collected in this run: 2026Q2 (through 2026-06-30). Event case: the March 2020 pandemic shock, corresponding to 2020Q1.

This result is used to decide“which external risks and which business steps to check first”. The existing models are exploratory association analysis; what is new here is a transparent monitoring scoring rule, **not real risk scores that the models had already been trained to produce**.

## 1. Business financial stress monitoring summary

{overview}

Scores range 0–100 and cover only four external financial proxies. A high score means financial stress should be checked first relative to a fixed historical baseline; **it does not mean default probability, expected loss or the safety of the business as a whole**. The score difference cannot show that FICC is riskier than ECS.

ECS means Equity Clearing & Settlement, corresponding to NSCC clearing and DTC settlement in the kickoff. Public financial material has no standalone ECS segment, so the larger of the two indices is used as the monitoring proxy for the related business. This is a screening rule chosen for this run, not a DTCC standard. The 2026Q2 proxy is NSCC and the 2020Q1 proxy is DTC. Both legal entities include business outside ECS, so the proxy cannot be treated as the actual ECS score, and the two revenues cannot be added as ECS revenue.

## 2. How each external financial signal forms the score

Below is the driver breakdown for **2026Q2**.“Contribution points”are the points this signal adds to the total index of the legal entity, not the standalone risk severity of that category. The four contributions add up to the total index; displayed values may differ by 0.1 after rounding.

{driver_table('2026Q2')}

For example, the FICC funding market spread item scores 38.0, meaning it contributed 38.0 of the 50.4 total index this time. The raw signal is only a quarterly maximum SOFR−EFFR of 8 basis points and cannot be read as FICC already being short of funding. A zero VIX change item only means the quarterly average VIX did not rise, not that the market carried no risk; VIX level, portfolio concentration and similar are not part of this score. Credit conditions changed very little yet sit at the 45.5 historical percentile, showing that percentiles describe ranking only, not economic severity.

The two kinds of policy announcements stay as context and are not yet written as risk scores:

{policy_table}

“Max association strength”is the largest absolute Spearman across the three financial change indicators; it does not indicate the direction of impact. Regulatory announcements still need to be checked for business relevance, rule requirements, deadlines and cost; monetary policy announcements need to be classified as easing or tightening, by facility and by who they apply to. Counts alone cannot do this.

## 3. Coverage of all project risk families

All 12 families of the Cleansed Risk Taxonomy provided by the user are kept here; the four financial proxies are an external dimension of one family and cannot stand in for all risk families.

{table(['Risk family', 'FICC current scope', 'ECS related scope', 'What can be judged now / what is missing'], coverage_rows)}

N/A means it cannot be quantified from existing data and must not be filled with 0. The legal/regulatory and strategy families have announcement activity proxies but still lack real risk labels.

## 4. Scoring method and model evidence

1. Risk signal transformation: quarterly increase in average VIX, quarterly increase in average NFCICREDIT, quarterly maximum SOFR−EFFR take positive values only; the quarter-end change in the 10-year Treasury yield takes the absolute value. Both rising and falling yields can reprice positions, and the profit/loss direction for specific positions is unknown.
2. Fixed reference distribution: 2020Q1–2025Q2, 22 quarters. For positive stress, the“external stress percentile”=100×is the share of reference quarters with stress not above the current value; non-positive stress scores 0, and ties are included in the share. The reference distribution is rebuilt from the current local data vintage, not the version published at the time.
3. For each legal entity, the largest absolute Spearman per proxy is taken across revenue growth, operating margin change and net margin change, and the four are normalized into weights.
4. Each contribution = external stress percentile × business weight; business index = sum of the four contributions. ECS-related index = max(NSCC index, DTC index).

{weight_table}

Weights come from existing full-sample descriptive associations (through 2026Q2); they are not Ridge coefficients, causal effects or validated risk weights. The 2020Q1 case is therefore a **retrospective look back**, and the model cannot be claimed to have warned in 2020. Correlations use absolute values and only measure potential monitoring relevance: rising revenue may also come with more workload and guarantee pressure.

None of the existing 78 association comparisons passed the exploratory FDR 5% check; of the 13 business indicator groups, only 5 beat the control model in a very small hold-out sample. The scores cannot yet be used for formal limits, capital allocation or loss forecasting. Choosing the maximum correlation also amplifies exploratory results; independent event labels, business exposure and out-of-sample calibration are needed in future.

## 5. Selected event: market turmoil from the pandemic in March 2020

2020Q1 is the quarter with the highest FICC and ECS-related financial monitoring indices among the 26 quarters from 2020Q1 to 2026Q2. FICC is 98.4 and the ECS-related proxy is 98.4. With equal weights on the four items, this quarter still ranks first, with an equal-weight index of 97.7. **This is a high financial-stress screening window, not a confirmed loss window.**

{driver_table('2020Q1')}

These are quarterly aggregates covering January to March and cannot be treated as a risk score for any single day. The case observation range is March 2020; a quarter-end rate fall of 1.22 percentage points also does not mean yields fell throughout the month.

### Event transmission table

{chain_table}

For market background see the [March market review in the Federal Reserve 2020 Financial Stability Report]({urls['fed_event']}); for FICC volumes and settlement results see the [DTCC review of March 2020, published 2022-02-22]({urls['ficc_event']}); for NSCC guarantees, risk management and annual results see the [NSCC 2020/2019 annual report]({urls['nscc_annual']}), PDF pages 24 and 26.

FICC MBSD also has a candidate chain linked to agency MBS market turmoil: MBS spreads and volatility → member position and collateral risk → margin and liquidity management. The Federal Reserve report records MBS market stress, but this case lacks enough evidence to quantify the March MBSD margin increase or losses, so this candidate chain is not written up as a validated company loss.

### Same-period financial indicators, to help separate stress from performance

{table(['Legal entity', '2020Q1 revenue (USD millions)', '2020Q1 operating margin'], business_rows)}

The above comes from the existing business_quarterly_financials.csv and the corresponding original financial documents, describing performance in the quarter, not the net impact of the pandemic. Revenue growth cannot all be attributed to this one event; fees, refunds, rebates, seasonality and other businesses may all affect results. The FICC business outcomes this case can confirm are mainly higher clearing volume and orderly settlement; direct data on ECS losses and DTC settlement fail rates is still missing.

## 6. Fields usable for a future event dataset

event_id, time of occurrence and observation window, report time, original source, risk family, external risk signal, related business line, exposure step, mechanism description, evidence status, actual change in business indicators, mitigation, whether a default/loss occurred, and reasons for missing data should each be stored. This example is saved as event_case_2020_03.json and event_transmission_chain.csv.

Case text and quarterly scores are not ready-made supervised-learning loss labels. In particular, the“98.4 score”must not be used as a training target for real losses, or the model would only learn to repeat this scoring rule. Any future automated scoring needs human-reviewed event severity, actual operational outcomes or exposure labels, keeping publication times so training never uses after-the-fact information.

## 7. Sources, calculations and delivery record

- Model basis: results/risk_business_associations.csv, results/analysis_summary.json.
- Risk signals: data/risk_quarterly.csv; [VIXCLS](https://fred.stlouisfed.org/series/VIXCLS), [DGS10](https://fred.stlouisfed.org/series/DGS10), [NFCICREDIT](https://fred.stlouisfed.org/series/NFCICREDIT), [SOFR](https://fred.stlouisfed.org/series/SOFR), [EFFR](https://fred.stlouisfed.org/series/EFFR) and the official Federal Reserve announcement archive.
- Business and taxonomy scope: kickoff slides 9, 10 and 12, and the Cleansed Risk Taxonomy.
- New checks: historical percentiles re-verified independently with sorted counts; checked that weights sum to 1, score range, ECS aggregation and equal-weight sensitivity. All passed.
- NSCC The original annual report is saved in the project, and PDF pages 24 and 26 used in the case were extracted. case_sources_manifest.json records source, access method and file hashes.
- To add a before/after margin comparison, the old PQD download addresses for 2019Q4 and 2020Q1 were tried and both returned 404. Margin values from search snippets were therefore not added to the case; this run does not claim to have downloaded these two reports.
- Existing model notes, models and data were not modified. The scoring and case from this run are saved separately in the risk_scores_and_event_case folder.

Generated at (UTC):{summary['generated_at_utc']}.
'''
(HERE / 'FICC_ECS_Risk_Monitoring_and_Event_Transmission_Guide.md').write_text(report, encoding='utf-8')

receipt = {'schemaVersion': 1, 'items': [
    {'id': 'financial-monitoring-score', 'title': 'FICC and ECS-related business financial stress monitoring', 'queries': [
        {'id': 'computed-scores', 'source': {
            'label': 'Local public data and exploratory association results',
            'files': ['risk_quarterly.csv','risk_business_associations.csv','scoring_summary.json'],
            'links': ['https://fred.stlouisfed.org/series/VIXCLS','https://fred.stlouisfed.org/series/DGS10','https://fred.stlouisfed.org/series/NFCICREDIT','https://fred.stlouisfed.org/series/SOFR','https://fred.stlouisfed.org/series/EFFR'],
            'metricDefinitions': [
                {'label': 'Financial stress monitoring index', 'definition': 'Four historical stress percentiles weighted by exploratory business association weights, range 0 to 100.'},
                {'label': 'ECS related proxy', 'definition': 'NSCC and the larger of the DTC legal-entity financial monitoring indices.'},
            ],
            'filters': ['Reference distribution: 2020Q1 to 2025Q2, 22 quarters','Business association: largest absolute Spearman across three financial change indicators, normalized across the four financial proxies'],
            'caveats': ['The score is a new after-the-fact monitoring rule, not a calibrated default probability, real loss or formal risk rating.', 'NSCC and DTC include business outside ECS; ECS has no standalone segment data.', 'None of the existing 78 association comparisons passed the exploratory FDR 5% check; weights use descriptive associations through 2026Q2.'],
            'executedAt': summary['generated_at_utc'],
            'evidenceFlow': [{'kind':'validation','title':'Calculation check','body':'Independent sorted counts match the original percentile calculation, weights sum to 1, scores are within 0 to 100 and ECS aggregation is consistent; equal-weight scoring also ranks 2020Q1 as the highest quarter.'}],
        }, 'reportingPeriod': 'Latest business quarter 2026Q2; historical event quarter 2020Q1',
         'columns': ['quarter','FICC monitoring index','ECS related proxy index','NSCC monitoring index','DTC monitoring index'],
         'rows': [{'quarter':q, 'FICC monitoring index':round(totals.loc[q,'FICC_financial_monitoring_index'],1),
                   'ECS related proxy index':round(totals.loc[q,'ECS_related_proxy_index'],1),
                   'NSCC monitoring index':round(totals.loc[q,'NSCC_financial_monitoring_index'],1),
                   'DTC monitoring index':round(totals.loc[q,'DTC_financial_monitoring_index'],1)} for q in ['2026Q2','2020Q1']],
         'methods': [{'language':'calculation','code':'Stress percentile = 100 × share of reference quarters with stress not above the current value; non-positive stress percentile is 0. Business index=Σ(stress percentile × normalized max absolute Spearman weight). ECS-related proxy = max(NSCC index,DTC index).'}]},
    ]},
    {'id':'march-2020-ficc-event','title':'2020 March 2020 stress entered FICC clearing business', 'queries': [
        {'id':'fed-market-review','source': {'label':'Federal Reserve 2020 Financial Stability Report','links':[urls['fed_event']],
            'caveats':['A review of market mechanisms cannot quantify any FICC member exposure or loss.']},
         'summary':'2020 In March 2020, liquidity in Treasury and agency MBS markets deteriorated, with selling pressure and constrained dealer intermediation capacity.','reportingPeriod':'2020 March 2020'},
        {'id':'dtcc-ficc-review','source': {'label':'DTCC review of FICC pandemic market volatility','links':[urls['ficc_event']],
            'caveats':['The roughly 43% increase compares with the usual daily average and cannot be treated as a quarterly average or net risk exposure.']},
         'summary':'FICC Daily Treasury clearing volume exceeded USD 6 trillion, about 43% above the usual daily average; processing and settlement stayed orderly, and ceasing to act for one member did not lead to loss allocation to other members.',
         'reportingPeriod':'2020 March 2020 event; review published February 22, 2022'},
    ]},
    {'id':'ecs-transmission-and-evidence-limit','title':'ECS risk mechanism and verifiable outcomes','queries': [
        {'id':'nscc-financial-statement','source': {'label':'NSCC 2020 and 2019 audited annual report','links':[urls['nscc_annual']],
             'files':['NSCC_Annual_2020_2019.pdf'],
             'caveats':['no participant defaults on the described guarantee obligations for the full year, which does not mean zero delay for all trades and does not imply zero DTC incidents.','This case has no quantified evidence of standalone March ECS margin, DTC fail rates or losses.'],
             'evidenceFlow':[{'kind':'source','title':'annual report Note 15 and 16','body':'Read the guarantee obligation and no-participant-default statements on page 24 of the local original PDF, and the intraday portfolio calculation and additional margin mechanism on page 26.'}]},
         'summary':'NSCC trade guarantee and risk margin link market volatility with member funding preparation; in 2020 and 2019 there were no participant defaults on the guarantee obligations described in Note 15.',
         'reportingPeriod':'2020 and 2019 fiscal years; there is a data gap for the monthly results of the March case'},
    ]},
]}
(HERE / 'inline_sources.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8')
print('Chinese report and source receipt prepared.')
