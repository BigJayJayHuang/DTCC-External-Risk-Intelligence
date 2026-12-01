# FICC and ECS risk monitoring table and historical event transmission case

Prepared: 2026-10-05. Latest business quarter collected in this run: 2026Q2 (through 2026-06-30). Event case: the March 2020 pandemic shock, corresponding to 2020Q1.

This result is used to decide “which external risks and which business steps to check first”. The existing models are exploratory association analysis; what is new here is a transparent monitoring scoring rule, **not real risk scores that the models had already been trained to produce**.

## 1. Business financial stress monitoring summary

| Scoring scope | 2026Q2 | 2020Q1 event window | Interpretation scope |
| --- | --- | --- | --- |
| FICC | 50.4 | 98.4 | FICC legal entity: four external financial stress monitors |
| ECS related proxy | 43.4 | 98.4 | the larger of the NSCC and DTC legal-entity monitoring indices |
| NSCC | 43.4 | 98.0 | includes business outside ECS; cannot be treated as standalone ECS financials |
| DTC | 33.4 | 98.4 | includes asset services and other business outside ECS |

Scores range 0–100 and cover only four external financial proxies. A high score means financial stress should be checked first relative to a fixed historical baseline; **it does not mean default probability, expected loss or the safety of the business as a whole**. The score difference cannot show that FICC is riskier than ECS.

ECS means Equity Clearing & Settlement, corresponding to NSCC clearing and DTC settlement in the kickoff. Public financial material has no standalone ECS segment, so the larger of the two indices is used as the monitoring proxy for the related business. This is a screening rule chosen for this run, not a DTCC standard. The 2026Q2 proxy is NSCC and the 2020Q1 proxy is DTC. Both legal entities include business outside ECS, so the proxy cannot be treated as the actual ECS score, and the two revenues cannot be added as ECS revenue.

## 2. How each external financial signal forms the score

Below is the driver breakdown for **2026Q2**. “Contribution points” are the points this signal adds to the total index of the legal entity, not the standalone risk severity of that category. The four contributions add up to the total index; displayed values may differ by 0.1 after rounding.

| External risk dimension | Raw signal | External stress percentile (0–100) | FICC contribution | NSCC contribution | DTC contribution |
| --- | --- | --- | --- | --- | --- |
| Rising market volatility | -10.36% | 0.0 | 0.0 | 0.0 | 0.0 |
| Rate repricing | +0.14 percentage points | 27.3 | 4.6 | 6.8 | 8.8 |
| Tightening credit conditions | +0.000538 index points | 45.5 | 7.8 | 10.0 | 8.2 |
| Funding market spread stress | 8 basis points | 81.8 | 38.0 | 26.7 | 16.4 |

For example, the FICC funding market spread item scores 38.0, meaning it contributed 38.0 of the 50.4 total index this time. The raw signal is only a quarterly maximum SOFR−EFFR of 8 basis points and cannot be read as FICC already being short of funding. A zero VIX change item only means the quarterly average VIX did not rise, not that the market carried no risk; VIX level, portfolio concentration and similar are not part of this score. Credit conditions changed very little yet sit at the 45.5 historical percentile, showing that percentiles describe ranking only, not economic severity.

The two kinds of policy announcements stay as context and are not yet written as risk scores:

| External activity proxy | 2026Q2 count | 2020Q1 count | FICC max association strength | NSCC max association strength | DTC max association strength | Risk score |
| --- | --- | --- | --- | --- | --- | --- |
| Regulatory announcements | 21 | 27 | 0.130 | 0.151 | 0.222 | N/A: count is not risk severity |
| Monetary policy announcements | 4 | 19 | 0.115 | 0.460 | 0.122 | N/A: count is not risk severity |

“Max association strength” is the largest absolute Spearman across the three financial change indicators; it does not indicate the direction of impact. Regulatory announcements still need to be checked for business relevance, rule requirements, deadlines and cost; monetary policy announcements need to be classified as easing or tightening, by facility and by who they apply to. Counts alone cannot do this.

## 3. Coverage of all project risk families

All 12 families of the Cleansed Risk Taxonomy provided by the user are kept here; the four financial proxies are an external dimension of one family and cannot stand in for all risk families.

| Risk family | FICC current scope | ECS-related scope | What can be judged now / what is missing |
| --- | --- | --- | --- |
| Business continuity | N/A | N/A | missing outage, disaster-recovery failover and staff availability data |
| Cybersecurity and information protection | N/A | N/A | missing verified attack events, vulnerability exposure and impact labels |
| Information technology | N/A | N/A | missing system outage, capacity and latency data |
| Data management | N/A | N/A | missing business data error, completeness and timeliness indicators |
| Processing and operations | N/A | N/A | missing comparable error rates, settlement fail rates and operational event labels |
| Clearing and settlement financial risk | 50.4 (partial proxy) | 43.4 (related proxy) | four external proxies form the financial stress monitoring index; real exposure or losses cannot be scored |
| Corporate finance | N/A | N/A | financial performance is the business indicator being explained and cannot be used directly as a corporate finance risk label |
| Model | N/A | N/A | model validity checks are not a quantified label of business model risk |
| Legal and regulatory compliance | N/A | N/A | regulatory announcement counts carry no relevance, severity, implementation deadline or cost labels |
| Third party | N/A | N/A | missing vendor incident and business dependency data |
| People and human capital | N/A | N/A | missing staff turnover, key role and operational error data |
| Strategy | N/A | N/A | monetary policy announcement counts carry no policy direction or business impact labels |

N/A means it cannot be quantified from existing data and must not be filled with 0. The legal/regulatory and strategy families have announcement activity proxies but still lack real risk labels.

## 4. Scoring method and model evidence

1. Risk signal transformation: quarterly increase in average VIX, quarterly increase in average NFCICREDIT, quarterly maximum SOFR−EFFR take positive values only; the quarter-end change in the 10-year Treasury yield takes the absolute value. Both rising and falling yields can reprice positions, and the profit/loss direction for specific positions is unknown.
2. Fixed reference distribution: 2020Q1–2025Q2, 22 quarters. For positive stress, the “external stress percentile”=100×is the share of reference quarters with stress not above the current value; non-positive stress scores 0, and ties are included in the share. The reference distribution is rebuilt from the current local data vintage, not the version published at the time.
3. For each legal entity, the largest absolute Spearman per proxy is taken across revenue growth, operating margin change and net margin change, and the four are normalized into weights.
4. Each contribution = external stress percentile × business weight; business index = sum of the four contributions. ECS-related index = max(NSCC index, DTC index).

| Risk dimension | FICC weight | NSCC weight | DTC weight |
| --- | --- | --- | --- |
| Rising market volatility | 19.6% | 20.6% | 29.8% |
| Rate repricing | 16.8% | 24.8% | 32.1% |
| Tightening credit conditions | 17.1% | 21.9% | 18.1% |
| Funding market spread stress | 46.5% | 32.6% | 20.0% |

Weights come from existing full-sample descriptive associations (through 2026Q2); they are not Ridge coefficients, causal effects or validated risk weights. The 2020Q1 case is therefore a **retrospective look back**, and the model cannot be claimed to have warned in 2020. Correlations use absolute values and only measure potential monitoring relevance: rising revenue may also come with more workload and guarantee pressure.

None of the existing 78 association comparisons passed the exploratory FDR 5% check; of the 13 business indicator groups, only 5 beat the control model in a very small hold-out sample. The scores cannot yet be used for formal limits, capital allocation or loss forecasting. Choosing the maximum correlation also amplifies exploratory results; independent event labels, business exposure and out-of-sample calibration are needed in future.

## 5. Selected event: market turmoil from the pandemic in March 2020

2020Q1 is the quarter with the highest FICC and ECS-related financial monitoring indices among the 26 quarters from 2020Q1 to 2026Q2. FICC is 98.4 and the ECS-related proxy is 98.4. With equal weights on the four items, this quarter still ranks first, with an equal-weight index of 97.7. **This is a high financial-stress screening window, not a confirmed loss window.**

| External risk dimension | Raw signal | External stress percentile (0–100) | FICC contribution | NSCC contribution | DTC contribution |
| --- | --- | --- | --- | --- | --- |
| Rising market volatility | +123.26% | 100.0 | 19.6 | 20.6 | 29.8 |
| Rate repricing | -1.22 percentage points | 100.0 | 16.8 | 24.8 | 32.1 |
| Tightening credit conditions | +0.125385 index points | 90.9 | 15.6 | 19.9 | 16.5 |
| Funding market spread stress | 29 basis points | 100.0 | 46.5 | 32.6 | 20.0 |

These are quarterly aggregates covering January to March and cannot be treated as a risk score for any single day. The case observation range is March 2020; a quarter-end rate fall of 1.22 percentage points also does not mean yields fell throughout the month.

### Event transmission table

| Transmission stage | What happened or may happen | Evidence and limits |
| --- | --- | --- |
| 1. External event | Pandemic shock and rising cash demand; investors adjusted or sold assets. | The pandemic and market turmoil are observed facts; the motives of specific institutions cannot be generalized. |
| 2. Market risk signal | Liquidity in Treasury and agency MBS markets deteriorated and repriced; the local quarterly average VIX rose 123.26%. | Federal Reserve reviews support market dysfunction; quarterly values come from existing public series. A quarterly change does not equal the direction every day. |
| 3A. Into FICC/GSD | Member cash Treasury and repo activity entered GSD clearing; clearing volume, position risk and management work increased. | DTCC confirms FICC daily Treasury clearing volume exceeded USD 6 trillion in March 2020, about 43% above the usual daily average. This cannot be read as net exposure, loss or the full-quarter daily average. |
| 4A. FICC Risk mechanism | Trading and price moves affect guaranteed exposure and margin management; members need to prepare funds and eligible collateral. If a member cannot perform, the CCP must handle its positions. | This is the transmission mechanism; specific member margin, default probability or a FICC shortfall cannot be inferred from VIX or the funding spread. Treasury futures margin cannot be treated as FICC cash Treasury margin. |
| 5A. FICC Actual outcome | High stress entered clearing workload and risk management, but processing and settlement stayed orderly. | DTCC states that it ceased to act for one member at the time, with no adverse market impact and no losses allocated to other members. This does not mean that no risk existed. |
| 3B. Into ECS/NSCC | Changes in equity, ETF and other prices and unsettled positions entered NSCC net clearing and trade guarantee. | This is the NSCC business mechanism; this case did not obtain standalone ECS daily exposure or margin increases for March 2020. |
| 4B. ECS Risk mechanism | NSCC adjusts margin based on unsettled portfolio risk; member cash and securities delivery needs continue into DTC settlement. | The NSCC 2020 annual report confirms intraday calculation and the mechanism for additional margin when needed. DTC delays, failures or losses are only conditional consequences, with no direct quantified evidence in this case. |
| 5B. ECS Confirmable outcome | Risk management and collateral preparation are the steps to monitor closely; this must not be written up as a member default that occurred. | The NSCC annual report states: in 2020 and 2019 there were no participant defaults on the guarantee obligations described in Note 15. A full-year figure cannot replace the March settlement fail rate, nor be extended to zero DTC incidents. |

For market background see the [March market review in the Federal Reserve 2020 Financial Stability Report](https://www.federalreserve.gov/publications/2020-november-financial-stability-report-borrowing.htm); for FICC volumes and settlement results see the [DTCC review of March 2020, published 2022-02-22](https://www.dtcc.com/insights/2022/making-the-us-treasury-market-safer-for-all-participants); for NSCC guarantees, risk management and annual results see the [NSCC 2020/2019 annual report](https://www.dtcc.com/-/media/Files/Downloads/legal/financials/2020/NSCC-Annual-Financial-Statements-2020-and-2019.pdf), PDF pages 24 and 26.

FICC MBSD also has a candidate chain linked to agency MBS market turmoil: MBS spreads and volatility → member position and collateral risk → margin and liquidity management. The Federal Reserve report records MBS market stress, but this case lacks enough evidence to quantify the March MBSD margin increase or losses, so this candidate chain is not written up as a validated company loss.

### Same-period financial indicators, to help separate stress from performance

| Legal entity | 2020Q1 revenue (USD millions) | 2020Q1 operating margin |
| --- | --- | --- |
| DTC | 116.69 | 23.38% |
| FICC | 81.32 | 19.53% |
| NSCC | 140.80 | 32.15% |

The above comes from the existing business_quarterly_financials.csv and the corresponding original financial documents, describing performance in the quarter, not the net impact of the pandemic. Revenue growth cannot all be attributed to this one event; fees, refunds, rebates, seasonality and other businesses may all affect results. The FICC business outcomes this case can confirm are mainly higher clearing volume and orderly settlement; direct data on ECS losses and DTC settlement fail rates is still missing.

## 6. Fields usable for a future event dataset

event_id, time of occurrence and observation window, report time, original source, risk family, external risk signal, related business line, exposure step, mechanism description, evidence status, actual change in business indicators, mitigation, whether a default/loss occurred, and reasons for missing data should each be stored. This example is saved as event_case_2020_03.json and event_transmission_chain.csv.

Case text and quarterly scores are not ready-made supervised-learning loss labels. In particular, the “98.4 score” must not be used as a training target for real losses, or the model would only learn to repeat this scoring rule. Any future automated scoring needs human-reviewed event severity, actual operational outcomes or exposure labels, keeping publication times so training never uses after-the-fact information.

## 7. Sources, calculations and delivery record

- Model basis: results/risk_business_associations.csv, results/analysis_summary.json.
- Risk signals: data/risk_quarterly.csv; [VIXCLS](https://fred.stlouisfed.org/series/VIXCLS), [DGS10](https://fred.stlouisfed.org/series/DGS10), [NFCICREDIT](https://fred.stlouisfed.org/series/NFCICREDIT), [SOFR](https://fred.stlouisfed.org/series/SOFR), [EFFR](https://fred.stlouisfed.org/series/EFFR) and the official Federal Reserve announcement archive.
- Business and taxonomy scope: kickoff slides 9, 10 and 12, and the Cleansed Risk Taxonomy.
- New checks: historical percentiles re-verified independently with sorted counts; checked that weights sum to 1, score range, ECS aggregation and equal-weight sensitivity. All passed.
- NSCC The original annual report is saved in the project, and PDF pages 24 and 26 used in the case were extracted. case_sources_manifest.json records source, access method and file hashes.
- To add a before/after margin comparison, the old PQD download addresses for 2019Q4 and 2020Q1 were tried and both returned 404. Margin values from search snippets were therefore not added to the case; this run does not claim to have downloaded these two reports.
- Existing model notes, models and data were not modified. The scoring and case from this run are saved separately in the risk_scores_and_event_case folder.

Generated at (UTC): 2026-10-05T23:52:34.063542+00:00.
