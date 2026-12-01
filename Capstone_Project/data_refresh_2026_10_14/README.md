# Ten business lines: public data refresh (2026-10-14)

News in this refresh was screened for **2026-10-07 to 2026-10-14**, i.e. after October 6. Known publication times are converted to America/New_York; records with only a source date keep a time-zone uncertainty flag. October 14 is a partial day within the fetch window. Fetch time, news publication date and data reporting period are stored separately.

- This period stores **142** news, notice and regulatory-filing records. Documents are not the same as independent events.
- **73 have extractable full text** and 1 stores an official public table; 66 Federal Register documents have complete API metadata, but their web text is blocked for automated access; 2 other full-text downloads were refused.
- **19** market series were fetched, of which **12** have observations in this period, for a total of **52 non-missing values**. Two older weekly money-fund series stopped in 2021 and are not used as signals for this period.
- Added **28 indicator values** of daily FICC activity and obtained the monthly volume history shared by GSD/MBSD; latest month **2026-09**.
- Newly compiled: ECS/ITP monthly operations snapshot **18 rows**, ETF reference list **6156 rows**, RDS public weekly reports **8 files**, WIS industry money-fund asset table **36 rows**.
- Asset Services Underwriting history totals **188 months / 752 rows**, latest **2026-08**. A further **20** public business-scale indicators were extracted and deduplicated.

The business histories and snapshots above are newly obtained material with different reporting periods; they must not be described collectively as new October business results. PQD and the official financial catalog still end at **2026Q2**; earlier quarterly samples and model reports are kept. This refresh only updates collection, processing and candidate mappings; no models were retrained and no new business risk scores were produced.

## What each business line needs

| Business line | Public information and inputs obtained | Key internal indicator gaps |
|---|---|---|
| FICC | Repo/Treasury rates, trade fails, Sponsored activity, GSD/MBSD monthly volume, rules and PQD | Latest margin/funding coverage still depends on the next quarterly disclosure |
| ECS | Equity volatility, ETF list, NSCC/DTC processing volumes, netting rate and fail-rate snapshots | Full monthly service quality, backlogs and ECS-only financials |
| RDS | EU/UK EMIR Weekly reports, UK SFTR, TIW CDS data, reporting rules and data-quality notices | Rejection/correction rates, timeliness, client and jurisdiction concentration |
| WIS | Industry fund assets and flow proxies, fund/insurance/private-market scale snapshots, service notices | Volumes by product, exception rates, redemption backlogs and standalone financials |
| ITP | CTM/TradeSuite ID volumes, affirmation and same-day matching rates, ALERT, T+1 information | Continuous history of exception rates, latency, SSI errors and client concentration |
| Asset Services | Monthly issuance count/amount, corporate action/tax notices, custody scale | Corporate action performance, payment errors, reconciliation and issuer concentration |
| DAS | Securities tokenization service/rule notices, DTC disclosure framework, surrounding digital-asset environment | Service volumes, balances, conversion/settlement failures and chain concentration |
| DDA | Platform/interoperability notices, external vulnerabilities and cloud-service incidents | Platform availability, API latency, remediation time and vendor exposure |
| Data Services | Shared ETF, underwriting, CDS and money-market material and data-quality notices | Data latency, completeness, subscription retention and standalone revenue |
| Consulting | Rules, deadlines, industry readiness and consulting-topic notices | Project backlog, utilization, delivery cycle and project margin |

## How shared data avoids duplication

Each URL in the source register has exactly one collection job. One source can map to several business lines; the links are stored in `shared_source_business_mapping.csv`. News is deduplicated by normalized source URL, and document-to-business links are stored separately in `news_business_links.csv`. Retries after network failures keep their attempt records; nothing is fetched twice because several business lines use it.

Examples: GSD and MBSD monthly volumes come from the same XML file; ECS and ITP operating metrics share Equities by the Numbers; DAS and DDA share digital-asset announcements; RDS and Data Services share CDS data and public reports; WIS and Data Services share industry money-fund assets. Identical TIW market-share indicators are merged into one fact, keeping the evidence from both pages.

DTC asset counts are disclosed with two levels of precision (1.4M and 1.44M) on different product pages; each source and definition is kept and they are not added together. Revenue and margin of the legal entities NSCC/DTC cannot be allocated directly to all business lines under them.

## Which files to open first

| File | Contents |
|---|---|
| `data/ten_business_data_requirements.csv` | Information, vulnerability indicators, sources and frequency needed for each of the ten business lines |
| `data/shared_source_business_mapping.csv` | Many-to-many links between data sources and business lines |
| `data/news_increment_2026_10_07_to_14.csv` / `.jsonl` | Documents for this period, raw-evidence paths and candidate labels |
| `data/market_increment_2026_10_07_to_14.csv` | Market observations for this period, missing values kept |
| `data/market_observations_updated.csv` | Current version appended to the earlier history, suitable for further research |
| `data/daily_market_signals_increment.csv` | Daily monitoring values and historical thresholds for the original seven indicators |
| `data/ficc_daily_operations_increment.csv` | Repo index, fail amounts and Sponsored activity for this period |
| `data/ficc_gsd_mbsd_monthly_volumes.csv` | GSD/MBSD monthly volumes extracted from the shared source |
| `data/ecs_itp_monthly_operations_snapshot.csv` | Processing volume, affirmation rate, matching rate and fail rate |
| `data/asset_services_underwriting_monthly.csv` | Monthly underwriting history, stored by security type |
| `data/rds_report_inventory.csv` | RDS report date, region and index of original files |
| `data/wis_industry_money_market_assets.csv` | Whole-industry asset table, with fund/investor levels |
| `data/business_public_snapshot_metrics.csv` | Business scale disclosed on official pages, with reporting period and lower-bound/estimate flags |
| `data/business_internal_data_gaps.csv` | Internal business indicators not yet publicly available |
| `data/source_and_content_gaps.csv` | Actual issues such as refused downloads and full-text gaps |
| `Public_Data_Refresh_Quality_Checks.ipynb` | Executed checks of evidence, keys, dates, units and links |
| `shared_public_data.sqlite3` | Shared database that stores each fact once and business links separately |

## Reproduction and scope

The collector only uses public URLs; it does not log in to internal systems or create cloud resources. Raw responses and SHA-256 hashes are stored in `raw/` and `source_manifest.json`; copies of earlier inputs are pinned in `inputs/prior/`. The ICI tables were compiled after reading the public web page because the automated HTML download returned 403, so the evidence is explicitly labelled as a transcription of a public table, not a successful HTML download.

Run the scripts below in order inside the existing Capstone project. This folder is the fixed October 14 snapshot; re-running the same URL reuses the saved response for recovery/reproduction. Later updates should create a new dated folder and update the source window, and must not present this cache as a new fetch.

```bash
risk_business_ml/.venv/bin/python data_refresh_2026_10_14/src/collect_public_data.py
risk_business_ml/.venv/bin/python data_refresh_2026_10_14/src/process_public_data.py
risk_business_ml/.venv/bin/python data_refresh_2026_10_14/src/build_business_plan.py
risk_business_ml/.venv/bin/python data_refresh_2026_10_14/src/execute_quality_notebook.py
```

Requires Python, pandas, numpy, BeautifulSoup, python-dateutil, openpyxl, pypdf, nbformat, nbclient, ipykernel and nbconvert; the original project environment already has these dependencies. Collection uses the system curl and needs no API key. `process_public_data.py` reuses the original news-cleaning helpers and earlier inputs, so a full live reproduction should run inside the existing project. The quality checks of the fixed snapshot can read the earlier inputs pinned in this package.

