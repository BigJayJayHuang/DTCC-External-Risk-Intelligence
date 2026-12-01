"""Build a Chinese report and execute the portable analysis notebook."""
from pathlib import Path
import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
import nbformat as nbf
from jupyter_client import KernelManager
from jupyter_client.kernelspec import KernelSpecManager
from nbclient import NotebookClient
from nbconvert import HTMLExporter

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
RESULTS = ROOT / 'results'
REPORT = 'Twelve_Risk_Families_Association_Analysis.md'
NOTEBOOK = 'Twelve_Risk_Families_FICC_ECS.ipynb'

def fmt(v):
    return 'N/A' if pd.isna(v) else f'{v:+.3f}'

def md_table(frame):
    columns = list(frame.columns)
    rows = ['| ' + ' | '.join(columns) + ' |', '| ' + ' | '.join(['---'] * len(columns)) + ' |']
    rows.extend('| ' + ' | '.join(str(v).replace('|', '/') for v in row) + ' |' for row in frame.itertuples(index=False, name=None))
    return '\n'.join(rows)

def tables():
    matrix = pd.read_csv(RESULTS / 'twelve_family_revenue_association_matrix.csv')
    definitions = pd.read_csv(DATA / 'expanded_risk_dictionary.csv')
    coverage = pd.read_csv(DATA / 'collection_coverage.csv')
    display = pd.DataFrame({'Risk family': matrix.family_zh})
    source_rows = []
    for row in matrix.itertuples():
        d = definitions[definitions.feature == row.primary_feature].iloc[0]
        c = coverage[(coverage.feature == row.primary_feature) & coverage.entity_scope.isin(['ALL', 'CLEARING', 'FICC'])].iloc[0]
        source_rows.append({'Risk family': row.family_zh, 'Primary indicator': d.label_zh,
                            'Source': d.source, 'Valid risk quarters': f'{c.first_quarter}—{c.last_quarter};{c.quarters}periods'})
    for entity, label in [('FICC', 'FICC'), ('NSCC', 'NSCC: ECS clearing side'), ('DTC', 'DTC: ECS settlement side')]:
        display[label] = [f'{fmt(rho)}(n={int(n)})' if pd.notna(rho) else 'N/A: no applicable indicator'
                          for rho, n in zip(matrix[entity + '_same_quarter_rho'], matrix[entity + '_same_quarter_n'])]
    display.to_csv(RESULTS / 'Twelve_Risk_Families_Revenue_Association_Summary.csv', index=False, encoding='utf-8-sig')
    return matrix, definitions, pd.DataFrame(source_rows), display

def manifests():
    original = json.loads((ROOT.parent / 'raw/business_documents/source_manifest.json').read_text())
    pqd = []
    for d in original['documents']:
        destination = ROOT / 'raw/pqd_sources' / Path(d['file']).name
        if destination.exists():
            actual = hashlib.sha256(destination.read_bytes()).hexdigest()
            assert actual == d['sha256']
            pqd.append({'file': str(destination.relative_to(ROOT)), 'sha256': actual,
                        'source_urls': d.get('source_urls', []),
                        'collection_timestamps_utc': d.get('collection_timestamps_utc', []),
                        'reporting_period': d.get('reporting_period')})
    seeds = []
    for name in ['legacy_risk_quarterly.csv', 'legacy_analysis_panel.csv', 'business_quarterly_financials.csv',
                 'business_quarterly_operations.csv', 'business_metric_provenance.csv']:
        path = DATA / name
        seeds.append({'file': 'data/' + name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                      'role': 'Preserved input from the previous verified local public-data analysis'})
    (ROOT / 'reused_input_manifest.json').write_text(json.dumps({'pqd_workbooks': pqd, 'preserved_inputs': seeds}, ensure_ascii=False, indent=2))
    # Financial PDFs remain in the original project. The package includes their
    # exact public URLs, hashes and disclosure periods alongside the processed input.
    financial = [d for d in original['documents'] if d.get('document_kind') == 'financial_statements']
    (ROOT / 'business_financial_source_manifest.json').write_text(json.dumps({'documents': financial,
        'raw_pdf_location_note': 'Original PDFs are preserved in the parent project; this package carries processed financial inputs and source provenance, not duplicate PDFs.'}, ensure_ascii=False, indent=2))

def report(matrix, definitions, coverage, display):
    summary = json.loads((RESULTS / 'expanded_analysis_summary.json').read_text())
    common = pd.read_csv(RESULTS / 'common_calendar_revenue_associations.csv')
    common_display = pd.DataFrame({'Risk family': common.family_zh})
    for e in ['FICC', 'NSCC', 'DTC']:
        common_display[e + ': same 12 quarters ρ'] = common[e + '_rho'].map(fmt)
    associations = pd.read_csv(RESULTS / 'expanded_risk_business_associations.csv')
    selected = associations[(associations.metric == 'revenue_growth_pct') &
        (((associations.entity == 'NSCC') & associations.risk_feature.isin(['cloud_infrastructure_incidents', 'cloud_data_service_incidents'])) |
         ((associations.entity == 'DTC') & (associations.risk_feature == 'workspace_provider_incidents')) |
         ((associations.entity == 'FICC') & (associations.risk_feature == 'treasury_bill_yield_volatility')))]
    rows = []
    for r in selected.itertuples():
        rows.append({'Business line/indicator': r.entity + '/' + r.risk_label_zh, 'Pairing': 'Same quarter' if r.lag_quarters == 0 else 'risk → next quarter',
                     'n': r.n_quarters, 'raw ρ': fmt(r.spearman_rho), 'seasonal/trend adjusted ρ': fmt(r.season_trend_adjusted_spearman),
                     '95% block resampling interval': f'[{fmt(r.spearman_block_ci_low)}, {fmt(r.spearman_block_ci_high)}]'})
    own = associations[(associations.risk_feature == 'own_liquidity_buffer_pressure') &
                       (associations.metric == 'revenue_growth_pct')]
    own_rows = pd.DataFrame([{'Business line': r.entity, 'Pairing': 'Same quarter' if r.lag_quarters == 0 else 'risk → next quarter',
                             'ρ': fmt(r.spearman_rho), 'n': r.n_quarters} for r in own.itertuples()])
    manifest = json.loads((ROOT / 'source_manifest.json').read_text())
    times = [datetime.fromisoformat(r['fetched_at_utc']) for r in manifest if r.get('status') == 'downloaded']
    collection_local = min(times).astimezone(ZoneInfo('America/New_York')).strftime('%Y-%m-%d %H:%M') + '—' + max(times).astimezone(ZoneInfo('America/New_York')).strftime('%Y-%m-%d %H:%M')
    content = f'''# FICC and ECS: public-data association analysis of twelve risk families

This run built quantifiable indicators for the **12 risk families** of the original taxonomy: **20 primary and supplemental indicators, 26 applicable-scope series and 572 quarterly risk observations**. FICC and NSCC both cover 12 families; DTC covers 10. Here“coverage”means there is a public risk signal or proxy to explore, not that all real business exposure for that family has been obtained.

New public source collection time:**{collection_local}, US Eastern**; UTC times are saved per file in the source manifest. Analysis uniformly ends at **2026Q2**; the earliest external data starts in 2019Q1 and valid business quarters start in 2020. Newer raw records are kept in the evidence files but not mixed into the analysis through 2026Q2.

This is an **association study** after expanding risk data. None of the 482 same-quarter or lagged comparisons passed the exploratory 5% multiple-testing threshold. The table below can therefore be used to raise questions for later validation, not to conclude that risk causes loss, give loss probabilities or rank business risk.

## Business definitions and“correlation”what is actually being compared

ECS means Equity Clearing & Settlement. Public reports have no directly usable standalone ECS financial series, so this run uses **NSCC legal-entity revenue as the clearing-side proxy and DTC legal-entity revenue as the settlement-side proxy**. Their scope may differ from the ECS management business boundary; they cannot be added mechanically, and no ECS total score was assembled from the largest correlations.

Main table comparison: the Spearman correlation between the quarterly value of the primary risk indicator and the **same-quarter quarter-on-quarter revenue growth** of the business. Revenue growth = (this quarter revenue / previous calendar quarter revenue − 1) × 100%. When the previous quarter revenue is missing, that quarter growth stays missing.

ρ ranges from −1 to +1. A positive value means quarters with high risk indicators usually also have higher revenue growth; a negative value means quarters with high risk indicators usually have lower revenue growth. It says nothing about whether the risk itself is good or bad, nor that revenue changes were caused by that risk. Trading activity, rates, fee policy and reporting definitions may all affect the result together. n is the number of quarters with data on both sides.

## Twelve primary indicators and collection coverage

Each family first fixes one primary indicator with public history and a traceable definition, and only then computes associations; coefficients with the largest absolute value were not picked by business result. Other indicators are kept in the full details.

{md_table(coverage)}

Sources and interpretation limits:

- Business continuity uses [OpenFEMA disaster declaration data](https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries), removing county-level duplicates and then counting major disasters by declaration date. A sensitivity indicator excluding biological declarations is also kept. National declaration counts cannot identify whether any DTCC site was hit or went down.
- Cybersecurity uses the [CISA Known Exploited Vulnerabilities catalog](https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json); dateAdded is the date of listing. The analysis starts in 2022Q1 to avoid the bulk entry when the catalog launched in 2021. Without a DTCC software asset inventory, vulnerabilities cannot be concluded to affect DTCC.
- Information technology, data management and third parties use official historical service incident notices for selected cloud infrastructure, cloud data services and office services respectively, for example [Compute Engine history](https://status.cloud.google.com/products/L3ggmi3Jy4xJmgodFA9K/history), [Cloud SQL history](https://status.cloud.google.com/products/hV87iK5DcEXKgWU2kDri/history), [Gmail history](https://www.google.com/appsstatus/dashboard/products/prPt2Yra2CbGsbEm9cpC/history). Multi-year history pages for 11 products were downloaded, rather than inferring past“no outages”from JSON that only covers recent periods. Each group is deduplicated by incident ID; the IT and data groups may share incidents and cannot be added. **DTCC use of these services is not yet verified; these are only external environment proxies.** Service incidents can include outages and degraded performance; notice counts cannot distinguish severity and scope, and changes in notice policy may also change the series.
- Processing and operations use DTCC PQD 17.3.1, clearing core system outages over the past 12 months; the core system unavailability share 17.2.1 is supplemental. Shared clearing systems are not standalone incident counts per business line and do not cover all manual processing errors. DTC has no applicable primary indicator, so it is left blank.
- Model risk uses the margin backtesting exceedance share from DTCC PQD 6.5.3 = 100% − coverage. FICC is aggregated using GSD and MBSD 6.5.2 backtesting observation counts as weights, explicitly a research calculation; the original values and cell evidence for each division are kept. The indicator is a model performance signal, not a model design error or actual loss label. DTC has no corresponding clearing margin backtesting indicator.
- The primary indicator for clearing financial risk is the quarterly maximum spread between [SOFR](https://fred.stlouisfed.org/series/SOFR) and [EFFR](https://fred.stlouisfed.org/series/EFFR), plus market volatility, long-end rates and credit-condition changes. All are external market signals, not member defaults or margin shortfalls.
- The cross-business primary indicator for corporate finance is the quarterly standard deviation of daily [Federal Reserve three-month Treasury yield DGS3MO](https://fred.stlouisfed.org/series/DGS3MO), in percentage points, as a cash reinvestment environment signal. The ratio of liquid net assets to semi-annual operating expenses from PQD 15.1.1/15.1.2 is also extracted for a supplemental analysis closer to the company itself.
- Legal and regulatory uses final rules published by the SEC, CFTC and Federal Reserve in the [Federal Register official API](https://www.federalregister.gov/reader-aids/developer-resources/rest-api), which include administrative and other financial business rules. The 517 documents match the API total; rule counts only represent change activity, not the severity of compliance violations.
- Human capital uses the [finance and insurance industry quits rate JTU5200QUR](https://fred.stlouisfed.org/series/JTU5200QUR) published by the US Bureau of Labor Statistics via FRED. It is not DTCC staff turnover; the original series is not seasonally adjusted, so a quarterly seasonal adjustment is also done.
- Strategy uses [US economic policy uncertainty USEPUINDXM](https://fred.stlouisfed.org/series/USEPUINDXM) compiled by Baker, Bloom and Davis and published via FRED, supplemented by Federal Reserve monetary policy announcement counts. It is a strategic environment signal and cannot replace specific project failure or competition indicators.

## Same-quarter revenue associations: all families

{md_table(display)}

N/A means the applicable business indicator is missing, not a correlation of zero. Valid periods differ by row, so families cannot be ranked by absolute value alone.

![Twelve-family revenue associations](results/figures/twelve_family_revenue_heatmap.png)

## Which leads merit further validation

NSCC technology service incident proxy vs revenue growth, same quarter ρ = −0.495(16 quarters); the data service incident proxy is −0.432(16 quarters). Both block resampling intervals cross zero; after controlling for season and trend the absolute value falls to about 0.21. The negative correlation is a lead, but statistical support is still insufficient.

DTC vs office service incident notices is +0.597 same quarter and next quarter −0.391. This cannot be read as“service incidents making DTC more profitable”. There is no vendor relationship evidence, and the direction is unstable across time pairings.

FICC short-term Treasury yield volatility is +0.381 same quarter and next quarter −0.099. Financial stress may come with changes in trading demand; rising revenue also does not mean lower settlement safety risk.

{md_table(pd.DataFrame(rows))}

![Same-quarter vs next-quarter comparison](results/figures/same_vs_next_quarter_associations.png)

## Re-check on the same set of quarters

To avoid the misleading effect of“comparing each family over different years”, the 12 quarters shared by all available primary indicators and the three business revenue series are also used:{', '.join(summary['common_calendar_quarters'])}. These quarters are not consecutive, so the result is still a subsample sensitivity check.

{md_table(common_display)}

NSCC technology and data service proxies within the common quarters remain at −0.415,−0.404 respectively; the FICC coefficients change from positive over the full available period to small negatives. The coefficient between the corporate finance primary proxy and NSCC changes from −0.059 to −0.497. **Sample selection clearly affects the results, so correlation coefficients cannot currently be treated as stable risk transmission parameters.**

## Supplemental company own financial signal

Semi-annual operating expenses / liquid net assets: a higher ratio means liquid net assets provide a relatively smaller buffer against this expense scale. Only records annotated explicitly as quarter-end for 2023Q1–2026Q2 are used, 13 quarters, with earlier duplicated annual values removed. This is an endogenous financial state indicator, and expenses are mechanically related to profitability, so it cannot be used as an independent exogenous shock.

{md_table(own_rows)}

## What the full analysis includes

Besides revenue in the main table, the full details also compare operating margin change and net margin change for FICC, NSCC and DTC, and growth in daily average traded notional and trade count for FICC/GSD and FICC/MBSD, 13 business series in total. The 482 results include same-quarter and next-quarter relationships for each indicator, with Pearson, Spearman, number of paired quarters, period, interval, adjusted coefficients and interpretation limits.

The analysis first completes the calendar quarters and then shifts risk by one quarter, avoiding mismatches across missing periods. Missing values on either side are neither interpolated nor carried forward. Each comparison requires at least 8 quarters and 3 distinct values; results with fewer than 12 quarters are treated as limited samples. The relationship between risk at t and business at t+1 is a retrospective association; historical data uses the vintage collected in this run, and no strict as-of-the-time data vintage has been built, so usable forecasting ability cannot be claimed.

Intervals use 2,000 paired four-quarter circular block resampling draws; quarterly seasonal and linear trend adjustment, leave-one-year-out, excluding 2020 and indicator differencing checks are also done. Rolling past-12-month indicators use year-apart differences to check overlapping-window effects. Circular shifts serve as an exploratory reference, and BH multiple-testing correction is applied across the 482 comparisons; no result reaches the 5% threshold. Quarterly samples are very small and the circular-shift reference has low resolution, so failing does not prove that risk has no effect.

![Risk signal history](results/figures/expanded_risk_signal_history.png)

## What is complete and what still needs adding

Complete: public data indicators for 12 families, 20 primary/supplemental indicators, a reproducible 482-comparison association study, common-quarter re-checks, and saved original evidence and cell sources. 23 public source files were newly downloaded and 22 existing PQD workbooks reused. Some outage history, PQD quarters and financial quarters are missing, all kept explicitly in the coverage table.

Conclusions that cannot yet be drawn: how much actual loss each family causes, which services involved in events DTCC uses, which software vulnerabilities are actually exposed, the business impact of real staff turnover, and causal risk scores. These need, respectively, vendor/software asset mappings, incident and impact records, staff data, business exposure and loss or default labels. Without this data, correlations with public proxies cannot replace direct business evidence.

The common sample where all primary indicators and the three business revenues are complete has only 12 quarters, so not all risks were put into one machine-learning model. That would overfit easily. The current results are better suited to screening further data needs and validation questions. The original financial risk monitoring scores are kept and **were not relabelled as a twelve-family composite risk score**.

## File index

- `Twelve_Risk_Families_FICC_ECS.ipynb`: the analysis notebook run from a fresh kernel, with full tables and three charts; the HTML is its exported version.
- `results/Twelve_Risk_Families_Revenue_Association_Summary.csv`: the main table, which opens directly in Excel.
- `results/expanded_risk_business_associations.csv`: the full 482 results, including same-quarter/lagged, all business indicators and robustness checks.
- `results/common_calendar_revenue_associations.csv`: re-check results on unified quarters.
- `data/expanded_risk_dictionary.csv`,`data/collection_coverage.csv`: definitions, applicable scope, coverage period and limits of the 20 risk indicators.
- `data/expanded_risk_observations.csv`,`data/expanded_analysis_panel.csv`: quarterly risk values and full pairing table, with missing values left empty.
- `source_manifest.json`,`history_products.json`,`reused_input_manifest.json`: download sources, times, file hashes, product selection and reuse records.
- `data/pqd_risk_cell_evidence.csv`: source evidence of PQD file, sheet, row and column.

All earlier notes and original model files are kept; this run content is in the new `risk_category_expansion` folder.
'''
    (ROOT / REPORT).write_text(content)

def notebook():
    cells = []
    def md(s): cells.append(nbf.v4.new_markdown_cell(s))
    def code(s): cells.append(nbf.v4.new_code_cell(s))
    md('''# Twelve risk families and public-data associations with FICC / ECS

Signals or public proxies for 12 risk families have been collected, 20 indicators in total. ECS is observed separately on the NSCC clearing side and the DTC settlement side.

This notebook recomputes all associations and shows source coverage and robustness checks. Analysis through 2026Q2; this is not causal analysis, loss forecasting or a calibrated risk score. Coverage periods differ by family, and complete DTCC vendor, staff, incident or loss labels have not been obtained.

Original source download times (with time zone) are in `source_manifest.json`. The US Eastern collection date for this run is 2026-10-05, UTC 2026-10-06.''')
    code('''from pathlib import Path
import sys, json, io, contextlib
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from IPython.display import display
ROOT = Path.cwd()
if not (ROOT / 'data/expanded_risk_observations.csv').exists():
    ROOT = ROOT / 'risk_category_expansion'
assert (ROOT / 'data/expanded_risk_observations.csv').exists(), 'Run in this folder notebook'
sys.path.insert(0, str(ROOT / 'src'))
from analyze_expansion import run
from presentation import primary_heatmap, lag_comparison, risk_history
pd.set_option('display.max_colwidth', 80)
pd.set_option('display.max_rows', 40)
definitions = pd.read_csv(ROOT / 'data/expanded_risk_dictionary.csv')
coverage = pd.read_csv(ROOT / 'data/collection_coverage.csv')
observations = pd.read_csv(ROOT / 'data/expanded_risk_observations.csv')
display(pd.DataFrame({'Item': ['Risk family', 'distinct indicators', 'series including applicable scope', 'quarterly risk observations'],
                      'Count': [definitions.family.nunique(), definitions.feature.nunique(), len(definitions), len(observations)]}))''')
    md('''## 1. Coverage: confirm the data first, then discuss the business

The table below includes all primary and supplemental indicators. External announcements, industry data and DTCC own disclosures are distinguished in the definitions table; one indicator may apply to several entities. CISA dateAdded is the catalog addition date, and cloud product notices are not DTCC incident records. Missing quarters are never filled as“no risk”.''')
    code('''display(coverage[['family', 'label_zh', 'entity_scope', 'first_quarter', 'last_quarter', 'quarters', 'unique_values']].rename(
    columns={'family':'Risk family code','label_zh':'indicator','entity_scope':'Applicable scope','first_quarter':'First quarter','last_quarter':'Last quarter','quarters':'Observed quarters','unique_values':'Distinct values'}))
display(definitions[['label_zh','source','units','entity_scope','measurement_window','interpretation_limit']])''')
    md('''## 2. Recompute same-quarter and next-quarter associations

A complete calendar quarter index is built first, then shifted by one quarter; missing risk and business values both stay empty. At least 8 paired quarters with at least 3 distinct values each for risk and business. Uses Spearman / Pearson,2,000 four-quarter block resampling draws, seasonal and trend adjustment, leave-one-year-out and change sensitivity checks.

All data is the vintage collected in this run, and next-quarter associations are also retrospective analysis, not forecasts available at the time. Circular shifts and BH are exploratory references for small samples; multiple-testing results cannot be used to prove that a risk does not exist.''')
    code('''with contextlib.redirect_stdout(io.StringIO()):
    associations, matrix, summary = run()
display(pd.DataFrame({'Item':['business indicator series','same-quarter/lagged comparisons estimated','comparisons passing exploratory FDR 5%','FICC families covered','NSCC families covered','DTC families covered'],
    'Count':[summary['business_target_series'],len(associations),summary['passing_exploratory_fdr_5pct'],
            summary['FICC_families_with_primary_revenue_association'],summary['NSCC_families_with_primary_revenue_association'],summary['DTC_families_with_primary_revenue_association']]}))''')
    md('''## 3. Main table: twelve risk families vs quarter-on-quarter revenue growth

The primary indicator for each family is prespecified in the analysis script; the largest coefficient is not chosen by result.ρ > 0 means the two move in the same direction in quarterly ranking,ρ < 0 means opposite directions; it is not a risk score. Risk and revenue rising together cannot be read as“risk being favorable”or“the business being safer”.

ECS The two sides stay independent. DTC has no applicable clearing primary indicator for processing/operations or model risk; N/A is not zero.''')
    code('''view = pd.DataFrame({'Risk family':matrix.family_zh})
for entity in ['FICC','NSCC','DTC']:
    view[entity+' Same quarter ρ'] = matrix[entity+'_same_quarter_rho'].round(3)
    view[entity+' n'] = matrix[entity+'_same_quarter_n']
display(view)
fig = primary_heatmap(matrix)
display(fig); plt.close(fig)''')
    md('''## 4. Next-quarter relationships and uncertainty

Service incidents include outages, degraded performance and more; counts cannot distinguish severity, and notice policies may also change. The same-quarter negative correlation for the NSCC technology and data service proxies is about −0.495,−0.432, but the interval crosses zero and it weakens after seasonal/trend adjustment. The DTC office service incident proxy is +0.597 same quarter and next quarter −0.391, an unstable direction. Vendor relationships are not yet verified, so no specific business loss chain can be built on this.

The table below shows all NSCC primary indicators with 95% resampling intervals. With fewer than 12 quarters, the seasonal/trend adjustment with five controls is not computed. Resampling intervals do not change the fact that all comparisons fail multiple testing.''')
    code('''primary_map = dict(zip(matrix.family,matrix.primary_feature))
primary_rows = associations[(associations.metric=='revenue_growth_pct') &
    (associations.risk_feature==associations.family.map(primary_map))]
display(primary_rows[primary_rows.entity=='NSCC'][['family','lag_quarters','n_quarters','spearman_rho',
    'spearman_block_ci_low','spearman_block_ci_high','season_trend_adjusted_spearman','fdr_q_exploratory']].round(3))
fig = lag_comparison(matrix)
display(fig); plt.close(fig)''')
    md('''## 5. Re-checked on the same 12 quarters

This is the subsample where all applicable primary indicators and the three revenue series have values together; it is not a continuous period. The FICC technology and data proxies become small negatives within the common quarters, showing that the sample period affects direction. The two NSCC coefficients are still negative, but no causal or stable forecasting claim can be made.''')
    code('''common = pd.read_csv(ROOT / 'results/common_calendar_revenue_associations.csv')
print('Common quarters:', ', '.join(summary['common_calendar_quarters']))
display(common[['family_zh','FICC_rho','FICC_n','NSCC_rho','NSCC_n','DTC_rho','DTC_n']].round(3))''')
    md('''## 6. Company own financial, model and system indicators

PQD provide a more direct view than the external environment, but interpretation still needs limits: the model backtesting exceedance share is a past-12-month indicator; core outages are a rolling window for shared clearing systems; the liquid net assets to operating expenses ratio is an endogenous state. The FICC backtesting value is a research aggregate weighted by GSD/MBSD observations, not a rating published independently by DTCC.''')
    code('''own = associations[(associations.metric=='revenue_growth_pct') &
    associations.risk_feature.isin(['own_liquidity_buffer_pressure','margin_backtest_uncovered_pct','clearing_core_failures_12m']) &
    associations.entity.isin(['FICC','NSCC'])]
display(own[['entity','risk_label_zh','lag_quarters','n_quarters','spearman_rho','measurement_window','interpretation_limit']].round(3))
checks = pd.read_csv(ROOT/'data/backtest_coverage_reconciliation.csv')
print('Maximum difference between reported backtesting coverage and the coverage implied by counts (percentage points):',round(checks.difference_pp.abs().max(),6))
fig = risk_history()
display(fig); plt.close(fig)''')
    md('''## 7. Where results for all business indicators are

13 business indicators in total: revenue growth, operating margin and net margin change for the three legal entities, and growth in daily average traded notional and trade count for GSD / MBSD. The full 482 rows are saved in `results/expanded_risk_business_associations.csv`; below are comparison counts by business line and indicator, plus the NSCC operating margin same-quarter primary results.

The main table is not based on the assumption that“all risks only affect revenue”; revenue is simply one outcome variable that is convenient to show consistently.''')
    code('''display(associations.groupby(['entity','metric','lag_quarters']).size().rename('Number of comparisons').reset_index())
display(associations[(associations.entity=='NSCC') & (associations.metric=='operating_margin_change_pp') &
    (associations.lag_quarters==0) & (associations.risk_feature==associations.family.map(primary_map))]
    [['family','risk_label_zh','n_quarters','spearman_rho','season_trend_adjusted_spearman','fdr_q_exploratory']].round(3))''')
    md('''## 8. Conclusions and further data needs

12 families all have public signals available for exploration; FICC and NSCC cover 12 families, DTC covers 10. This run does not“complete”the real DTCC exposure for all families; several families rely on industry or selected service-provider proxies. None of the 482 comparisons passed the exploratory 5% multiple-testing threshold, and sample size and quarterly granularity also limit identification.

Next priorities are asset/vendor mappings, incident and business impact records, staff data, and loss or default labels. The common sample across all primary indicators has only 12 quarters, so no joint forecasting model over all risks is trained, to avoid manufacturing a high fit with an over-parameterized small-sample model. The existing financial monitoring scores and earlier materials are kept and are not relabelled as a twelve-family composite risk score.

Sources: [CISA official catalog](https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json), [OpenFEMA](https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries), [Compute Engine history](https://status.cloud.google.com/products/L3ggmi3Jy4xJmgodFA9K/history), [Cloud SQL history](https://status.cloud.google.com/products/hV87iK5DcEXKgWU2kDri/history), [Gmail history](https://www.google.com/appsstatus/dashboard/products/prPt2Yra2CbGsbEm9cpC/history), [BLS quits rate via FRED](https://fred.stlouisfed.org/series/JTU5200QUR), [Policy uncertainty via FRED](https://fred.stlouisfed.org/series/USEPUINDXM), [Federal Reserve three-month Treasury yield via FRED](https://fred.stlouisfed.org/series/DGS3MO), [Federal Register API](https://www.federalregister.gov/reader-aids/developer-resources/rest-api). Exact DTCC original PQD links are in `reused_input_manifest.json`, financial report links in `business_financial_source_manifest.json`, and financial metric page numbers and formulas in `data/business_metric_provenance.csv`.''')
    nb = nbf.v4.new_notebook(cells=cells, metadata={'kernelspec': {'name':'python3','display_name':'Python 3 (Capstone)','language':'python'},
                                                   'language_info':{'name':'python','version':'3.12'}})
    nbf.validate(nb)
    nbf.write(nb, ROOT/NOTEBOOK)
    for key, folder in [('MPLCONFIGDIR','.cache/matplotlib'),('IPYTHONDIR','.cache/ipython'),('JUPYTER_RUNTIME_DIR','.cache/jupyter')]:
        (ROOT/folder).mkdir(parents=True,exist_ok=True)
        os.environ[key] = str(ROOT/folder)
    with tempfile.TemporaryDirectory(prefix='capstone-risk-kernel-') as temporary:
        spec = Path(temporary)/'capstone';spec.mkdir()
        (spec/'kernel.json').write_text(json.dumps({'argv':[sys.executable,'-m','ipykernel_launcher','-f','{connection_file}'],
                                                   'display_name':'Capstone risk analysis','language':'python'}))
        manager = KernelManager(kernel_name='capstone',ip='127.0.0.1',kernel_spec_manager=KernelSpecManager(kernel_dirs=[temporary]))
        client = NotebookClient(nb,km=manager,timeout=180,startup_timeout=30,resources={'metadata':{'path':str(ROOT)}})
        try: client.execute()
        finally:
            if manager.has_kernel: manager.shutdown_kernel(now=True)
    nbf.validate(nb);nbf.write(nb,ROOT/NOTEBOOK)
    html,_ = HTMLExporter(template_name='lab').from_notebook_node(nb)
    (ROOT/NOTEBOOK.replace('.ipynb','.html')).write_text(html)
    print(json.dumps({'executed_code_cells':sum(c.cell_type=='code' for c in nb.cells),
                      'figure_outputs':sum('image/png' in o.get('data',{}) for c in nb.cells if c.cell_type=='code' for o in c.outputs),
                      'errors':sum(o.output_type=='error' for c in nb.cells if c.cell_type=='code' for o in c.outputs)}))

def receipt(matrix, coverage):
    source_definitions = {'label':'Public risk data and DTCC quarterly indicators',
        'files':[{'label':'expanded_risk_dictionary.csv'},{'label':'collection_coverage.csv'},
                 {'label':'expanded_risk_observations.csv'},{'label':'source_manifest.json'},{'label':'reused_input_manifest.json'}],
        'links':[{'label':'CISA Known Exploited Vulnerabilities catalog','href':'https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json'},
                 {'label':'OpenFEMA disaster declarations','href':'https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries'},
                 {'label':'Cloud SQL official incident history','href':'https://status.cloud.google.com/products/hV87iK5DcEXKgWU2kDri/history'},
                 {'label':'BLS finance and insurance quits rate via FRED','href':'https://fred.stlouisfed.org/series/JTU5200QUR'},
                 {'label':'Federal Register official API','href':'https://www.federalregister.gov/reader-aids/developer-resources/rest-api'}],
        'metricDefinitions':[{'label':'risk indicators','definition':'Risk indicators are public risk signals or proxy variables, not real DTCC loss, default or incident labels.'},
                             {'label':'family coverage','definition':'Family coverage means the family has at least one quantifiable, traceable historical public indicator.'}],
        'filters':['Risk analysis through:2026Q2','quarterly observations kept within each source valid coverage period'],
        'caveats':['12 family coverage does not mean all real DTCC risk exposure has been obtained.','DTCC use of the selected cloud and office service providers is not yet verified.','Service incident notices can include outages and degraded performance; counts do not distinguish severity, and notice policies may change.']}
    a = {'id':'risk-coverage','title':'New risk data covers all twelve families', 'queries':[{'id':'coverage','source':source_definitions,
        'reportingPeriod':'Valid risk quarters start from 2019Q1 / 2020Q1 / 2020Q4 / 2021Q3 / 2022Q1 depending on the source, all analyzed through 2026Q2.',
        'columns':list(coverage.columns),'rows':coverage.to_dict(orient='records')}]}
    rows = []
    for r in matrix.itertuples():
        d = {'Risk family':r.family_zh}
        for e in ['FICC','NSCC','DTC']:
            rho = getattr(r,e+'_same_quarter_rho')
            d[e+' ρ'] = round(rho,3) if pd.notna(rho) else None
            d[e+' n'] = int(getattr(r,e+'_same_quarter_n'))
        rows.append(d)
    b = {'id':'revenue-associations','title':'Same-quarter association of the twelve primary indicators with business revenue growth','queries':[{'id':'primary-revenue-matrix',
        'source':{'label':'Risk-business quarterly pairing results',
            'files':[{'label':'twelve_family_revenue_association_matrix.csv'},{'label':'expanded_risk_business_associations.csv'},
                     {'label':'business_quarterly_financials.csv'},{'label':'business_metric_provenance.csv'}],
            'metricDefinitions':[{'label':'revenue growth','definition':'Revenue growth is the percentage change in this quarter revenue relative to the previous full calendar quarter.'},
                                 {'label':'Spearman ρ','definition':'Spearman ρ is the correlation between the rankings of the risk indicator and revenue growth within the paired quarters.'},
                                 {'label':'n','definition':'n is the actual number of quarters where both indicators have values.'},
                                 {'label':'ECS proxy','definition':'NSCC and DTC serve separately as the legal-entity proxies for the ECS clearing and settlement sides and are kept independent.'}],
            'filters':['Business indicator: quarter-on-quarter revenue growth rate','Risk-business pairing: same calendar quarter','Indicator per family: primary indicator fixed before analysis','Missing values: not filled'],
            'caveats':['Valid periods differ by risk family, so business risk cannot be ranked by absolute coefficient.',
                       'DTC processing/operations and model risk lack applicable primary indicators; N/A is not zero.',
                       'All 482 extended comparisons fail exploratory BH multiple testing at 5%; samples are small and the circular-shift reference has low resolution.',
                       'Correlations are not causal effects, loss probabilities or calibrated risk scores.'],
            'evidenceFlow':[{'kind':'calculation','title':'Calculation method','detail':'Aligned by complete calendar quarter and rank correlations computed; lag-one-quarter, four-quarter block resampling, seasonal/trend adjustment and common-quarter checks are also kept.'}]},
        'reportingPeriod':'Valid business pairing quarters start in 2020 and end in 2026Q2; n varies with indicator and business coverage.',
        'columns':list(rows[0]),'rows':rows}]}
    (ROOT/'inline_sources.json').write_text(json.dumps({'schemaVersion':1,'items':[a,b]},ensure_ascii=False,indent=2,allow_nan=False))

def readme():
    (ROOT/'README.md').write_text('''# Twelve risk families: FICC / ECS associations

Start with Twelve_Risk_Families_Association_Analysis.md or the executed notebook.

The package contains 20 distinct risk indicators across 12 taxonomy families, 26 scoped series, 572 quarterly observations, and 482 same/next-quarter comparisons against 13 business series. ECS is represented separately by NSCC and DTC. These are exploratory associations, not causal effects or calibrated loss scores. All 482 comparisons fail exploratory BH FDR 5%.

Data cutoff: 2026Q2. New public snapshots were collected on 2026-10-05 America/New_York (2026-10-06 UTC); individual timestamps and hashes are in source_manifest.json. Reused PQD timestamps and hashes are separate. Official provider histories are selected products; DTCC supplier use is unverified. Missing history stays missing. DTC lacks two clearing-specific primary proxies.

To reproduce using the included snapshots in a Python 3.12 environment:

1. Install requirements.txt in your own virtual environment.
2. Run `python src/prepare_expansion.py` to rebuild risk observations from included public snapshots and PQD workbooks.
3. Run `python src/analyze_expansion.py` to rebuild the full association results.
4. Open and run Twelve_Risk_Families_FICC_ECS.ipynb from this directory to rebuild the plots and inspect results.

The original business financial PDFs are not duplicated in this package. Processed financial inputs, exact source URLs, hashes, PDF pages, derivation formulas and reporting periods are included for provenance. Re-extracting those original financial PDFs requires retrieving them from their recorded official public URLs or using the original parent project. The old financial risk seed is preserved, not independently re-collected in this expansion.

Optional source refresh: `python src/collect_sources.py`, then `python src/collect_histories.py`. Network access is required. FRED can intermittently fail; the delivered snapshots include successful retries with initial failures preserved in the manifest. Reconcile download success before rebuilding. A refresh uses current-vintage data and may change prior values.

Do not treat revenue associations as service reliability or realized loss. Further work needs direct asset/vendor exposure mapping, incidents, employee data and actual business-impact labels. Only 12 quarters overlap across all available primary proxies and revenue series; an all-risk joint machine-learning model would have too little data for credible validation.
''')
    (ROOT/'requirements.txt').write_text('''pandas==2.2.3
numpy==2.3.5
scipy==1.18.1
matplotlib==3.11.2
openpyxl==3.1.5
beautifulsoup4
lxml
nbformat
nbclient
nbconvert
ipykernel
''')

if __name__=='__main__':
    matrix,definitions,coverage,display = tables()
    manifests()
    report(matrix,definitions,coverage,display)
    receipt(matrix,coverage)
    readme()
    notebook()
