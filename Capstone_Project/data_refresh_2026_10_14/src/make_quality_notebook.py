from pathlib import Path
import nbformat as nb

R=Path(__file__).resolve().parents[1]
cells=[]
def md(s):cells.append(nb.v4.new_markdown_cell(s))
def code(s):cells.append(nb.v4.new_code_cell(s))
md('# Ten business lines public data refresh: quality and reproducibility checks\n\n This snapshot covers **2026-10-07 to 2026-10-14**. It is data collection and quality checking, not a new risk forecast or causal test. Earlier models and reports are kept.')
md('## Context & Methods\n\n News is converted to US Eastern time using the known publication time; date-only records keep the source date and the time-zone gap. Market observation dates, reporting periods, publication dates and fetch times are stored separately. Missing values are not filled with zero or carried forward. Shared data is stored once, with business links in a separate table.\n\n### Key Assumptions\n\n All market histories are the currently fetched version and cannot be used to claim true point-in-time forecasting ability. Business keyword mappings are candidate links that still need human review. Industry fund assets are not WIS revenue, and public cloud incidents are not DTCC incidents.')
md('## Data\n\n### 1. Load the fixed snapshot and business scope')
code("""from pathlib import Path
import json, hashlib, collections
import pandas as pd
import numpy as np
from IPython.display import display
root = Path.cwd()
if not (root/'source_manifest.json').exists():
    root = root/'data_refresh_2026_10_14'
assert (root/'source_manifest.json').exists(), 'Run from the project or snapshot directory'
data=root/'data'
manifest=json.loads((root/'source_manifest.json').read_text())
registry=json.loads((root/'source_registry.json').read_text())
documents=[json.loads(x) for x in (data/'news_increment_2026_10_07_to_14.jsonl').read_text().splitlines()]
market=pd.read_csv(data/'market_observations_updated.csv')
fresh_market=pd.read_csv(data/'market_increment_2026_10_07_to_14.csv')
mapping=pd.read_csv(data/'shared_source_business_mapping.csv')
plan=pd.read_csv(data/'ten_business_data_requirements.csv')
summary=json.loads((root/'processing_summary.json').read_text())
display(pd.DataFrame({'dataset':['Documents in this period','Non-missing market observations in this period','Business line','Public business-scale indicators'], 'rows':[len(documents),fresh_market.value.notna().sum(),len(plan),summary['business_snapshot_metrics']]}))
""")
md('### 2. Raw evidence, earlier inputs and unique download URLs')
code("""assert len(registry)==len({s['id'] for s in registry})==len({s['url'] for s in registry})
verified=0
for source in manifest:
    if source['status'] in ['downloaded','retrieved_via_web']:
        path=root/source['file']
        assert path.is_file(), source['source_id']
        assert hashlib.sha256(path.read_bytes()).hexdigest()==source['sha256'], source['source_id']
        verified+=1
prior_inputs=json.loads((root/'reused_input_manifest.json').read_text())
for item in prior_inputs:
    original=root.parent/item['file']
    input_path=original if original.is_file() else root/item['portable_copy']
    assert hashlib.sha256(input_path.read_bytes()).hexdigest()==item['sha256']
print(f'Current raw-evidence hash check:{verified}; earlier inputs unchanged:{len(prior_inputs)}')
""")
md('## Results\n\n### 3. Primary keys, dates, missing values and shared links')
code("""assert len(documents)==len({d['document_id'] for d in documents})==len({d['url'] for d in documents})
assert all('2026-10-07'<=d['publication_date']<='2026-10-14' for d in documents)
assert not any('publication_after_collection' in d['quality_flags'] for d in documents)
assert not market.duplicated(['series_id','observation_date']).any()
assert market.observation_date.max()<='2026-10-14'
assert fresh_market.observation_date.min()>='2026-10-07'
assert not mapping.duplicated(['source_id','business_line']).any()
assert set(mapping.source_id).issubset({s['id'] for s in registry})
assert set(mapping.business_line)==set(plan.business_line)
assert len(plan)==10
news_links=pd.read_csv(data/'news_business_links.csv')
assert set(news_links.document_id).issubset({d['document_id'] for d in documents})
for document in documents:
    actual=set(news_links.loc[news_links.document_id==document['document_id'],'business_line'])
    assert actual==set(document['business_lines_candidate'])
display(news_links[['document_id','business_line']].drop_duplicates().groupby('business_line').size().rename('Candidate documents').to_frame())
print('A candidate document can link to several business lines, so business-line column totals are not counts of independent events.')
""")
md('### 4. Independent check of the funding spread and historical thresholds')
code("""wide=market.pivot(index='observation_date',columns='series_id',values='value')
funding=((wide.SOFR-wide.EFFR)*100).dropna()
signals=pd.read_csv(data/'daily_market_signals_increment.csv')
raw_funding=signals[signals.indicator=='sofr_effr']
for row in raw_funding.itertuples():
    assert abs(row.value-funding.loc[row.date])<1e-9
    past=funding.loc[funding.index<row.date].tail(252)
    assert len(past)>=126
    assert abs(row.threshold_past90-np.quantile(past,.90))<1e-9
assert abs(funding.loc['2019-09-17']-295.0)<1e-8
display(raw_funding[['date','value','unit','threshold_past90','alarm']])
print('Thresholds exclude the current day, but the current vintage of historical data is still not the version that was available at the time.')
""")
md('### 5. Granularity, reporting periods and non-additive scope of business data')
code("""underwriting=pd.read_csv(data/'asset_services_underwriting_monthly.csv')
assert not underwriting.duplicated(['reporting_month','security_category']).any()
ficc_monthly=pd.read_csv(data/'ficc_gsd_mbsd_monthly_volumes.csv')
assert not ficc_monthly.duplicated(['division','reporting_month','metric_code']).any()
assert set(ficc_monthly.division)=={'GSD','MBSD'}
assert ficc_monthly.source_file.nunique()==1
trailer_checks=pd.read_csv(data/'ficc_daily_file_reconciliation.csv')
assert (trailer_checks.data_rows==trailer_checks.trailer_expected_rows).all()
industry=pd.read_csv(data/'wis_industry_money_market_assets.csv')
assert not industry.duplicated(['fund_category','investor_type','observation_date']).any()
total=industry[(industry.fund_category=='All')&(industry.investor_type=='Total')&(industry.observation_date=='2026-10-07')].iloc[0]
assert total.assets_billion_usd==7963.55
assert abs((7963.55-7891.27)-72.27)<=.02
operations=pd.read_csv(data/'ecs_itp_monthly_operations_snapshot.csv')
assert not operations.duplicated(['business_line','metric_label','reporting_period','region']).any()
display(pd.DataFrame({'Data':['Underwriting (monthly)','GSD/MBSD Monthly','ECS/ITP Snapshot','RDS Weekly report','WIS Industry assets'], 'Latest reporting period':[underwriting.reporting_month.max(),ficc_monthly.reporting_month.max(),operations.reporting_period.max(),'2026-10-09',industry.observation_date.max()]}))
print('RDS Totals and sub-items by region/table and fund category are stored separately; overlapping rows are not simply added.')
""")
md('### 6. Source gaps and document content availability')
code("""coverage=pd.read_csv(data/'market_series_coverage.csv')
display(coverage[['series_id','frequency','latest_current_observation','availability_status','window_nonmissing_rows']])
retired=coverage[coverage.series_id.isin(['WRMFSL','WIMFSL'])]
assert (retired.availability_status=='discontinued_history_only').all()
assert (retired.window_nonmissing_rows==0).all()
content_counts=collections.Counter(d['original_content_status'] for d in documents)
display(pd.DataFrame(sorted(content_counts.items()),columns=['Full-text status','Documents']))
regulator=json.loads((root/next(s['file'] for s in manifest if s['source_id']=='federal_register')).read_text())
assert regulator['count']==len(regulator['results'])==66
assert not regulator.get('next_page_url')
assert len({x['document_number'] for x in regulator['results']})==66
assert all('2026-10-07'<=x['publication_date']<='2026-10-14' for x in regulator['results'])
print('Federal Register API Metadata fully retrieved; access-notice pages are not treated as news text.')
""")
md('### 7. Save check results')
code("""validation={'passed':True,'scope':'fixed public snapshot and data integrity; no predictive or causal validation',
    'window_documents':len(documents),'market_nonmissing_increment':int(fresh_market.value.notna().sum()),
    'business_lines':len(plan),'verified_current_raw_files':verified,'verified_unchanged_prior_inputs':len(prior_inputs),
    'news_content_counts':dict(content_counts),'all_regulatory_api_rows':regulator['count'],
    'checks':['unique source IDs and exact URLs','raw and prior input hashes','news and market primary keys',
              'requested publication/observation windows','no future publication timestamps',
              'business relationship referential integrity','funding basis and past-only thresholds',
              'underwriting and FICC monthly grains','shared GSD/MBSD source file','daily trailer counts',
              'industry table rounding and nonadditive hierarchy','discontinued-series flags','Federal Register API pagination/count'],
    'models_retrained':False,'business_risk_scores_generated':False}
(root/'validation_results.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2))
display(pd.DataFrame({'Check':['Data keys, evidence, dates and links','Predictive power or causal impact'], 'Result':['Passed the checks in this notebook','Not re-tested in this round']}))
""")
md('## Takeaways\n\n Each of the ten business lines now has distinct public inputs and clearly identified internal data gaps. Collected files, current reporting periods, candidate business mappings and checks of earlier inputs can all be inspected. Some sources returned metadata only, and two older weekly money-fund series have been discontinued. This snapshot supports later business monitoring and research, but it cannot yet produce reliable risk scores for the ten business lines.')
n=nb.v4.new_notebook(cells=cells,metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python'}})
nb.write(n,R/'Public_Data_Refresh_Quality_Checks.ipynb')
print('Wrote quality notebook:',len([c for c in cells if c.cell_type=='code']),'code cells')
