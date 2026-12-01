# FICC and ECS: public-data association analysis of twelve risk families

This run built quantifiable indicators for the **12 risk families** of the original taxonomy: **20 primary and supplemental indicators, 26 applicable-scope series and 572 quarterly risk observations**. FICC and NSCC both cover 12 families; DTC covers 10. Here “coverage” means there is a public risk signal or proxy to explore, not that all real business exposure for that family has been obtained.

New public source collection time: **2026-10-05 20:13–2026-10-05 20:16, US Eastern**; UTC times are saved per file in the source manifest. Analysis uniformly ends at **2026Q2**; the earliest external data starts in 2019Q1 and valid business quarters start in 2020. Newer raw records are kept in the evidence files but not mixed into the analysis through 2026Q2.

This is an **association study** after expanding risk data. None of the 482 same-quarter or lagged comparisons passed the exploratory 5% multiple-testing threshold. The table below can therefore be used to raise questions for later validation, not to conclude that risk causes loss, give loss probabilities or rank business risk.

## Business definitions and “correlation” what is actually being compared

ECS means Equity Clearing & Settlement. Public reports have no directly usable standalone ECS financial series, so this run uses **NSCC legal-entity revenue as the clearing-side proxy and DTC legal-entity revenue as the settlement-side proxy**. Their scope may differ from the ECS management business boundary; they cannot be added mechanically, and no ECS total score was assembled from the largest correlations.

Main table comparison: the Spearman correlation between the quarterly value of the primary risk indicator and the **same-quarter quarter-on-quarter revenue growth** of the business. Revenue growth = (this quarter revenue / previous calendar quarter revenue − 1) × 100%. When the previous quarter revenue is missing, that quarter growth stays missing.

ρ ranges from −1 to +1. A positive value means quarters with high risk indicators usually also have higher revenue growth; a negative value means quarters with high risk indicators usually have lower revenue growth. It says nothing about whether the risk itself is good or bad, nor that revenue changes were caused by that risk. Trading activity, rates, fee policy and reporting definitions may all affect the result together. n is the number of quarters with data on both sides.

## Twelve primary indicators and collection coverage

Each family first fixes one primary indicator with public history and a traceable definition, and only then computes associations; coefficients with the largest absolute value were not picked by business result. Other indicators are kept in the full details.

| Risk family | Primary indicator | Source | Valid risk quarters |
| --- | --- | --- | --- |
| Business continuity | Number of US major disaster declarations | OpenFEMA DisasterDeclarationsSummaries v2 | 2019Q1–2026Q2; 30 periods |
| Cybersecurity and information protection | CISA Known Exploited Vulnerabilities catalog additions | CISA Known Exploited Vulnerabilities catalog | 2022Q1–2026Q2; 18 periods |
| Information technology | External cloud compute and network service incident notices | Google official product incident histories | 2022Q1–2026Q2; 18 periods |
| Data management | External cloud data service incident notices | Google official product incident histories | 2022Q1–2026Q2; 18 periods |
| Processing and operations | Clearing core system outages in the past 12 months | DTCC PQD 17.3.1 | 2021Q3–2025Q4; 17 periods |
| Clearing and settlement financial risk | SOFR−EFFR quarterly maximum spread | FRED SOFR/EFFR | 2020Q1–2026Q2; 26 periods |
| Corporate finance | Three-month Treasury yield volatility | FRED DGS3MO | 2019Q1–2026Q2; 30 periods |
| Model risk | Margin model backtesting exceedance share | DTCC PQD 6.5.3 | 2020Q4–2026Q2; 22 periods |
| Legal and regulatory compliance | Number of SEC/CFTC/Federal Reserve final rules published | Federal Register API: SEC/CFTC/Federal Reserve RULE publications | 2019Q1–2026Q2; 30 periods |
| Third-party risk | External office service provider incident notices | Google official product incident histories | 2022Q1–2026Q2; 18 periods |
| People and human capital | Finance and insurance industry quits rate | FRED JTU5200QUR | 2019Q1–2026Q2; 30 periods |
| Strategic risk | US economic policy uncertainty | FRED USEPUINDXM | 2019Q1–2026Q2; 30 periods |

Sources and interpretation limits:

- Business continuity uses [OpenFEMA disaster declaration data](https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries), removing county-level duplicates and then counting major disasters by declaration date. A sensitivity indicator excluding biological declarations is also kept. National declaration counts cannot identify whether any DTCC site was hit or went down.
- Cybersecurity uses the [CISA Known Exploited Vulnerabilities catalog](https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json); dateAdded is the date of listing. The analysis starts in 2022Q1 to avoid the bulk entry when the catalog launched in 2021. Without a DTCC software asset inventory, vulnerabilities cannot be concluded to affect DTCC.
- Information technology, data management and third parties use official historical service incident notices for selected cloud infrastructure, cloud data services and office services respectively, for example [Compute Engine history](https://status.cloud.google.com/products/L3ggmi3Jy4xJmgodFA9K/history), [Cloud SQL history](https://status.cloud.google.com/products/hV87iK5DcEXKgWU2kDri/history), [Gmail history](https://www.google.com/appsstatus/dashboard/products/prPt2Yra2CbGsbEm9cpC/history). Multi-year history pages for 11 products were downloaded, rather than inferring past “no outages” from JSON that only covers recent periods. Each group is deduplicated by incident ID; the IT and data groups may share incidents and cannot be added. **DTCC use of these services is not yet verified; these are only external environment proxies.** Service incidents can include outages and degraded performance; notice counts cannot distinguish severity and scope, and changes in notice policy may also change the series.
- Processing and operations use DTCC PQD 17.3.1, clearing core system outages over the past 12 months; the core system unavailability share 17.2.1 is supplemental. Shared clearing systems are not standalone incident counts per business line and do not cover all manual processing errors. DTC has no applicable primary indicator, so it is left blank.
- Model risk uses the margin backtesting exceedance share from DTCC PQD 6.5.3 = 100% − coverage. FICC is aggregated using GSD and MBSD 6.5.2 backtesting observation counts as weights, explicitly a research calculation; the original values and cell evidence for each division are kept. The indicator is a model performance signal, not a model design error or actual loss label. DTC has no corresponding clearing margin backtesting indicator.
- The primary indicator for clearing financial risk is the quarterly maximum spread between [SOFR](https://fred.stlouisfed.org/series/SOFR) and [EFFR](https://fred.stlouisfed.org/series/EFFR), plus market volatility, long-end rates and credit-condition changes. All are external market signals, not member defaults or margin shortfalls.
- The cross-business primary indicator for corporate finance is the quarterly standard deviation of daily [Federal Reserve three-month Treasury yield DGS3MO](https://fred.stlouisfed.org/series/DGS3MO), in percentage points, as a cash reinvestment environment signal. The ratio of liquid net assets to semi-annual operating expenses from PQD 15.1.1/15.1.2 is also extracted for a supplemental analysis closer to the company itself.
- Legal and regulatory uses final rules published by the SEC, CFTC and Federal Reserve in the [Federal Register official API](https://www.federalregister.gov/reader-aids/developer-resources/rest-api), which include administrative and other financial business rules. The 517 documents match the API total; rule counts only represent change activity, not the severity of compliance violations.
- Human capital uses the [finance and insurance industry quits rate JTU5200QUR](https://fred.stlouisfed.org/series/JTU5200QUR) published by the US Bureau of Labor Statistics via FRED. It is not DTCC staff turnover; the original series is not seasonally adjusted, so a quarterly seasonal adjustment is also done.
- Strategy uses [US economic policy uncertainty USEPUINDXM](https://fred.stlouisfed.org/series/USEPUINDXM) compiled by Baker, Bloom and Davis and published via FRED, supplemented by Federal Reserve monetary policy announcement counts. It is a strategic environment signal and cannot replace specific project failure or competition indicators.

## Same-quarter revenue associations: all families

| Risk family | FICC | NSCC: ECS clearing side | DTC: ECS settlement side |
| --- | --- | --- | --- |
| Business continuity | +0.264 (n=26) | -0.226 (n=20) | -0.061 (n=23) |
| Cybersecurity and information protection | -0.249 (n=18) | +0.241 (n=16) | +0.026 (n=16) |
| Information technology | +0.214 (n=18) | -0.495 (n=16) | -0.195 (n=16) |
| Data management | +0.225 (n=18) | -0.432 (n=16) | -0.209 (n=16) |
| Processing and operations | -0.046 (n=17) | -0.101 (n=16) | N/A: no applicable indicator |
| Clearing and settlement financial risk | +0.455 (n=26) | +0.380 (n=20) | +0.048 (n=23) |
| Corporate finance | +0.381 (n=26) | -0.059 (n=20) | +0.052 (n=23) |
| Model risk | +0.287 (n=22) | -0.235 (n=18) | N/A: no applicable indicator |
| Legal and regulatory compliance | +0.116 (n=26) | -0.017 (n=20) | -0.074 (n=23) |
| Third-party risk | +0.177 (n=18) | -0.385 (n=16) | +0.597 (n=16) |
| People and human capital | -0.046 (n=26) | -0.248 (n=20) | +0.062 (n=23) |
| Strategic risk | -0.156 (n=26) | +0.003 (n=20) | -0.110 (n=23) |

N/A means the applicable business indicator is missing, not a correlation of zero. Valid periods differ by row, so families cannot be ranked by absolute value alone.

![Twelve-family revenue associations](results/figures/twelve_family_revenue_heatmap.png)

## Which leads merit further validation

NSCC technology service incident proxy vs revenue growth, same quarter ρ = −0.495(16 quarters); the data service incident proxy is −0.432(16 quarters). Both block resampling intervals cross zero; after controlling for season and trend the absolute value falls to about 0.21. The negative correlation is a lead, but statistical support is still insufficient.

DTC vs office service incident notices is +0.597 same quarter and next quarter −0.391. This cannot be read as “service incidents making DTC more profitable”. There is no vendor relationship evidence, and the direction is unstable across time pairings.

FICC short-term Treasury yield volatility is +0.381 same quarter and next quarter −0.099. Financial stress may come with changes in trading demand; rising revenue also does not mean lower settlement safety risk.

| Business line/indicator | Pairing | n | raw ρ | seasonal/trend adjusted ρ | 95% block resampling interval |
| --- | --- | --- | --- | --- | --- |
| DTC/External office service provider incident notices | Same quarter | 16 | +0.597 | +0.444 | [+0.214, +0.849] |
| DTC/External office service provider incident notices | risk → next quarter | 15 | -0.391 | -0.439 | [-0.779, +0.199] |
| FICC/Three-month Treasury yield volatility | Same quarter | 26 | +0.381 | +0.408 | [-0.147, +0.725] |
| FICC/Three-month Treasury yield volatility | risk → next quarter | 26 | -0.099 | -0.159 | [-0.445, +0.165] |
| NSCC/External cloud data service incident notices | Same quarter | 16 | -0.432 | -0.211 | [-0.785, +0.312] |
| NSCC/External cloud data service incident notices | risk → next quarter | 15 | -0.220 | +0.540 | [-0.786, +0.493] |
| NSCC/External cloud compute and network service incident notices | Same quarter | 16 | -0.495 | -0.214 | [-0.704, +0.183] |
| NSCC/External cloud compute and network service incident notices | risk → next quarter | 15 | -0.248 | +0.541 | [-0.795, +0.382] |

![Same-quarter vs next-quarter comparison](results/figures/same_vs_next_quarter_associations.png)

## Re-check on the same set of quarters

To avoid the misleading effect of “comparing each family over different years”, the 12 quarters shared by all available primary indicators and the three business revenue series are also used:2022Q1, 2022Q2, 2022Q3, 2023Q2, 2023Q3, 2023Q4, 2024Q1, 2024Q2, 2024Q3, 2025Q1, 2025Q2, 2025Q3. These quarters are not consecutive, so the result is still a subsample sensitivity check.

| Risk family | FICC: same 12 quarters ρ | NSCC: same 12 quarters ρ | DTC: same 12 quarters ρ |
| --- | --- | --- | --- |
| Business continuity | +0.365 | -0.305 | -0.133 |
| Cybersecurity and information protection | -0.147 | +0.056 | +0.000 |
| Information technology | -0.112 | -0.415 | -0.281 |
| Data management | -0.035 | -0.404 | -0.292 |
| Processing and operations | -0.208 | -0.079 | N/A |
| Clearing and settlement financial risk | +0.501 | +0.357 | +0.368 |
| Corporate finance | +0.077 | -0.497 | +0.217 |
| Model risk | -0.084 | -0.126 | N/A |
| Legal and regulatory compliance | -0.135 | -0.244 | +0.439 |
| Third-party risk | +0.231 | -0.224 | +0.623 |
| People and human capital | -0.151 | -0.235 | -0.021 |
| Strategic risk | +0.028 | +0.042 | +0.266 |

NSCC technology and data service proxies within the common quarters remain at −0.415,−0.404 respectively; the FICC coefficients change from positive over the full available period to small negatives. The coefficient between the corporate finance primary proxy and NSCC changes from −0.059 to −0.497. **Sample selection clearly affects the results, so correlation coefficients cannot currently be treated as stable risk transmission parameters.**

## Supplemental company own financial signal

Semi-annual operating expenses / liquid net assets: a higher ratio means liquid net assets provide a relatively smaller buffer against this expense scale. Only records annotated explicitly as quarter-end for 2023Q1–2026Q2 are used, 13 quarters, with earlier duplicated annual values removed. This is an endogenous financial state indicator, and expenses are mechanically related to profitability, so it cannot be used as an independent exogenous shock.

| Business line | Pairing | ρ | n |
| --- | --- | --- | --- |
| FICC | Same quarter | +0.341 | 13 |
| FICC | risk → next quarter | +0.524 | 12 |
| NSCC | Same quarter | +0.182 | 11 |
| NSCC | risk → next quarter | -0.261 | 10 |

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
