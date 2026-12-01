from pathlib import Path
from datetime import datetime,timezone
from zipfile import ZipFile,ZIP_DEFLATED
import json,hashlib,collections,shutil
import pandas as pd

R=Path(__file__).resolve().parents[1];DATA=R/'data'
summary=json.loads((R/'processing_summary.json').read_text())
registry=json.loads((R/'source_registry.json').read_text())
manifest=json.loads((R/'source_manifest.json').read_text())
plan=json.loads((R/'business_requirements.json').read_text())
links=pd.read_csv(DATA/'shared_source_business_mapping.csv')
news=[json.loads(x) for x in (DATA/'news_increment_2026_10_07_to_14.jsonl').read_text().splitlines()]
profile=[]
for p in plan:
    b=p['business_line'];subset=links[links.business_line==b]
    profile.append({'business_line':b,'candidate_window_documents':sum(b in x['business_lines_candidate'] for x in news),'shared_sources_mapped':subset.source_id.nunique(),'data_state':'public data and candidates; internal gaps retained','internal_gap':p['business_data_gaps']})
pd.DataFrame(profile).to_csv(DATA/'ten_business_collection_coverage.csv',index=False,encoding='utf-8-sig')
sources_rows=[]
for r in manifest:
    sources_rows.append({k:r.get(k) for k in ['source_id','source_name','kind','status','url','file','collected_at_utc','http_status','sha256','error']})
pd.DataFrame(sources_rows).to_csv(DATA/'source_download_status.csv',index=False,encoding='utf-8-sig')
gaprows=[]
for r in manifest:
    if r['status']=='failed':gaprows.append({'source_id':r['source_id'],'gap':'public_download_unavailable','detail':r.get('error'),'action':'Keep metadata/evidence if available; do not replace missing contents with zero or bypass access controls.'})
for d in news:
    if d['original_content_status'] not in ['available','structured_public_table_capture']:
        gaprows.append({'source_id':d['source_id'],'document_id':d['document_id'],'gap':d['original_content_status'],'detail':d['url'],'action':'Publisher metadata retained; original contents not used for risk conclusions.'})
pd.DataFrame(gaprows).to_csv(DATA/'source_and_content_gaps.csv',index=False,encoding='utf-8-sig')

# Pin small prior inputs once, so the quality notebook can also be checked after exporting the snapshot.
reuse=json.loads((R/'reused_input_manifest.json').read_text())
inputs=R/'inputs/prior';inputs.mkdir(parents=True,exist_ok=True)
for item in reuse:
    source=R.parent/item['file'];target=inputs/(item['sha256'][:12]+'_'+source.name)
    if not target.exists():shutil.copyfile(source,target)
    assert hashlib.sha256(target.read_bytes()).hexdigest()==item['sha256']
    item['portable_copy']=str(target.relative_to(R))
(R/'reused_input_manifest.json').write_text(json.dumps(reuse,ensure_ascii=False,indent=2)+'\n')

coverage=pd.read_csv(DATA/'market_series_coverage.csv')
qproof=json.loads((R/'browser_listing_evidence.json').read_text())
lines=['# Ten business lines public data refresh | 2026-10-14','',
'News in this refresh was screened for **2026-10-07 to 2026-10-14**, i.e. after October 6. Known publication times are converted to America/New_York; records with only a source date keep a time-zone uncertainty flag. October 14 is a partial day within the fetch window. Fetch time, news publication date and data reporting period are stored separately.','',
f"- This period stores **{summary['window_documents']} ** news, notice and regulatory-filing records. Documents are not the same as independent events.",
f"- **{summary['original_content_status']['available']} have extractable full text** and 1 stores an official public table; 66 Federal Register documents have complete API metadata, but their web text is blocked for automated access; 2 other full-text downloads were refused.",
f"- Fetched **{summary['market_series']} ** market series, of which **{summary['market_series_with_window_observations']} ** have observations in this period, for a total of **{summary['market_window_nonmissing_rows']} non-missing values**. Two older weekly money-fund series stopped in 2021 and are not used as signals for this period.",
f"- Added daily FICC activity **{summary['ficc_daily_increment_rows']} indicator values**, and obtained the monthly volume history shared by GSD/MBSD; latest month **{summary['ficc_monthly_latest']}**.",
f"- Newly compiled: ECS/ITP monthly operations snapshot **{summary['ecs_itp_operations_rows']} rows**, ETF reference list **{summary['etf_reference_rows']} rows**, RDS public weekly reports **{summary['rds_reports']} files**, WIS industry money-fund asset table **{summary['wis_industry_asset_rows']} rows**.",
f"- Asset Services Underwriting history totals **{summary['underwriting_months']} months / {summary['underwriting_rows']} rows**, latest **{summary['underwriting_latest_month']}**. A further set of public business-scale indicators was extracted and deduplicated: **{summary['business_snapshot_metrics']} **.",
'',
'The business histories and snapshots above are newly obtained material with different reporting periods; they must not be described collectively as new October business results. PQD and the official financial catalog still end at **2026Q2**; earlier quarterly samples and model reports are kept. This refresh only updates collection, processing and candidate mappings; no models were retrained and no new business risk scores were produced.','',
'## What each business line needs','',
'| Business line | Public information and inputs obtained | Key internal indicator gaps |','|---|---|---|']
short={
'FICC':('Repo/Treasury rates, trade fails, Sponsored activity, GSD/MBSD monthly volume, rules and PQD','Latest margin/funding coverage still depends on the next quarterly disclosure'),
'ECS':('Equity volatility, ETF list, NSCC/DTC processing volumes, netting rate and fail-rate snapshots','Full monthly service quality, backlogs and ECS-only financials'),
'RDS':('EU/UK EMIR Weekly reports, UK SFTR, TIW CDS data, reporting rules and data-quality notices','Rejection/correction rates, timeliness, client and jurisdiction concentration'),
'WIS':('Industry fund assets and flow proxies, fund/insurance/private-market scale snapshots, service notices','Volumes by product, exception rates, redemption backlogs and standalone financials'),
'ITP':('CTM/TradeSuite ID volumes, affirmation and same-day matching rates, ALERT, T+1 information','Continuous history of exception rates, latency, SSI errors and client concentration'),
'Asset Services':('Monthly issuance count/amount, corporate action/tax notices, custody scale','Corporate action performance, payment errors, reconciliation and issuer concentration'),
'DAS':('Securities tokenization service/rule notices, DTC disclosure framework, surrounding digital-asset environment','Service volumes, balances, conversion/settlement failures and chain concentration'),
'DDA':('Platform/interoperability notices, external vulnerabilities and cloud-service incidents','Platform availability, API latency, remediation time and vendor exposure'),
'Data Services':('Shared ETF, underwriting, CDS and money-market material and data-quality notices','Data latency, completeness, subscription retention and standalone revenue'),
'Consulting':('Rules, deadlines, industry readiness and consulting-topic notices','Project backlog, utilization, delivery cycle and project margin')}
for b,(pub,gap) in short.items():lines.append(f'| {b} | {pub} | {gap} |')
lines += ['',
'## How shared data avoids duplication','',
'Each URL in the source register has exactly one collection job. One source can map to several business lines; the links are stored in `shared_source_business_mapping.csv`. News is deduplicated by normalized source URL, and document-to-business links are stored separately in `news_business_links.csv`. Retries after network failures keep their attempt records; nothing is fetched twice because several business lines use it.','',
'Examples: GSD and MBSD monthly volumes come from the same XML file; ECS and ITP operating metrics share Equities by the Numbers; DAS and DDA share digital-asset announcements; RDS and Data Services share CDS data and public reports; WIS and Data Services share industry money-fund assets. Identical TIW market-share indicators are merged into one fact, keeping the evidence from both pages.','',
'DTC Asset counts are disclosed with two levels of precision (1.4M and 1.44M) on different product pages; each source and definition is kept and they are not added together. Revenue and margin of the legal entities NSCC/DTC cannot be allocated directly to all business lines under them.','',
'## Which files to open first','',
'| File | Contents |','|---|---|',
'| `data/ten_business_data_requirements.csv` | Information, vulnerability indicators, sources and frequency needed for each of the ten business lines |',
'| `data/shared_source_business_mapping.csv` | Many-to-many links between data sources and business lines |',
'| `data/news_increment_2026_10_07_to_14.csv` / `.jsonl` | Documents for this period, raw-evidence paths and candidate labels |',
'| `data/market_increment_2026_10_07_to_14.csv` | Market observations for this period, missing values kept |',
'| `data/market_observations_updated.csv` | Current version appended to the earlier history, suitable for further research |',
'| `data/daily_market_signals_increment.csv` | Daily monitoring values and historical thresholds for the original seven indicators |',
'| `data/ficc_daily_operations_increment.csv` | Repo index, fail amounts and Sponsored activity for this period |',
'| `data/ficc_gsd_mbsd_monthly_volumes.csv` | GSD/MBSD monthly volumes extracted from the shared source |',
'| `data/ecs_itp_monthly_operations_snapshot.csv` | Processing volume, affirmation rate, matching rate and fail rate |',
'| `data/asset_services_underwriting_monthly.csv` | Monthly underwriting history, stored by security type |',
'| `data/rds_report_inventory.csv` | RDS Report date, region and index of original files |',
'| `data/wis_industry_money_market_assets.csv` | Whole-industry asset table, with fund/investor levels |',
'| `data/business_public_snapshot_metrics.csv` | Business scale disclosed on official pages, with reporting period and lower-bound/estimate flags |',
'| `data/business_internal_data_gaps.csv` | Internal business indicators not yet publicly available |',
'| `data/source_and_content_gaps.csv` | Actual issues such as refused downloads and full-text gaps |',
'| `Public_Data_Refresh_Quality_Checks.ipynb` | Executed checks of evidence, keys, dates, units and links |',
'| `shared_public_data.sqlite3` | Shared database that stores each fact once and business links separately |',
'',
'## Reproduction and scope','',
'The collector only uses public URLs; it does not log in to internal systems or create cloud resources. Raw responses and SHA-256 hashes are stored in `raw/` and `source_manifest.json`; copies of earlier inputs are pinned in `inputs/prior/`. The ICI tables were compiled after reading the public web page because the automated HTML download returned 403, so the evidence is explicitly labelled as a transcription of a public table, not a successful HTML download.','',
'Run the scripts below in order inside the existing Capstone project. This folder is the fixed October 14 snapshot; re-running the same URL reuses the saved response for recovery/reproduction. Later updates should create a new dated folder and update the source window, and must not present this cache as a new fetch.','',
'```bash',
'risk_business_ml/.venv/bin/python data_refresh_2026_10_14/src/collect_public_data.py',
'risk_business_ml/.venv/bin/python data_refresh_2026_10_14/src/process_public_data.py',
'risk_business_ml/.venv/bin/python data_refresh_2026_10_14/src/build_business_plan.py',
'risk_business_ml/.venv/bin/python data_refresh_2026_10_14/src/execute_quality_notebook.py',
'```','',
'Requires Python, pandas, numpy, BeautifulSoup, python-dateutil, openpyxl, pypdf, nbformat, nbclient, ipykernel and nbconvert; the original project environment already has these dependencies. Collection uses the system curl and needs no API key.`process_public_data.py` It reuses the original news-cleaning helpers and earlier inputs, so a full live reproduction should run inside the existing project. The quality checks of the fixed snapshot can read the earlier inputs pinned in this package.','',
'## English handoff','',
'This snapshot refreshes public news published after October 6 through the October 14 collection time and extends the collection plan to all ten kickoff business lines. Shared sources and documents are stored once, with business relationships maintained separately. Quantitative data include current market observations, FICC daily/monthly activity, ECS/ITP operations snapshots, RDS public repository reports, WIS industry fund assets, Asset Services underwriting history, and public business-scale measures.','',
'Reporting periods are retained. PQD and financial statements remain at 2026Q2, while other sources have different lags. Public proxies do not establish DTCC exposure, causal effects, segment revenue, or calibrated risk. DAS, DDA and Consulting still lack complete public internal KPI histories. Earlier research outputs are unchanged; this update does not retrain models.','']
(R/'README.md').write_text('\n'.join(lines))
spec={
 'snapshot_date':'2026-10-14','window_start':'2026-10-07','window_end':'2026-10-14',
 'news_grain':'one canonical document URL; publication, event and collection times separate',
 'market_grain':'series_id × original observation_date; measurement period retained',
 'source_mapping_grain':'source_id × business_line',
 'business_news_mapping_grain':'document_id × business_line × routing rule',
 'nonadditive_dimensions':['RDS jurisdictions and single/dual-sided reports','industry fund totals and subtypes','business snapshots shared between products','NSCC/DTC legal entities and business segments'],
 'no_zero_imputation':True,'no_forward_fill':True,'candidate_tags_are_not_impact':True,
 'news_false_negatives_possible':True,'models_retrained':False,
 'source_hashes_and_prior_inputs':True,'last_pqd_period':'2026Q2','last_financial_period':'2026Q2'}
(R/'data_contract.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n')
delivery={'snapshot':str(R),'generated_at_utc':datetime.now(timezone.utc).isoformat(),'summary':summary,'business_lines':len(plan),'shared_source_relationships':len(links),'unique_registered_urls':len(registry),'original_research_untouched':True}
(R/'delivery_summary.json').write_text(json.dumps(delivery,ensure_ascii=False,indent=2)+'\n')
print('Wrote bilingual handoff, business coverage, gap tables and pinned inputs')
