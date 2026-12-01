"""Create and execute the reader-facing analysis notebook and Chinese guide."""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

import nbformat as nbf
import pandas as pd
from jupyter_client import KernelManager
from jupyter_client.kernelspec import KernelSpecManager
from nbclient import NotebookClient
from nbconvert import HTMLExporter

from analyze import CHINESE_RISK_LABELS, RISK_FEATURES, RISK_LABELS, TARGET_LABELS

ROOT = Path(__file__).resolve().parents[1]


def markdown_table(df):
    columns = [str(c) for c in df.columns]
    result = ["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"]
    for _, row in df.iterrows():
        result.append("| " + " | ".join(str(v).replace("|", "/") for v in row) + " |")
    return "\n".join(result)


def guide_and_dictionary(quality, summary, associations, models):
    dictionary = [
        ("vix_change_pct", "Market volatility change", "100 × (Average VIX this quarter / average last quarter − 1)", "%", "VIXCLS", "Clearing and Settlement Financial Risks / margin sensitivity proxy", "Volatility environment proxy; cannot replace FICC portfolio VaR or a margin-shortfall label"),
        ("rate_change_pp", "Rate repricing", "10-year Treasury yield at quarter end − yield at prior quarter end", "percentage points", "DGS10", "Clearing and Settlement Financial Risks / interest-rate exposure proxy", "Rising rates do not necessarily lower business performance; individual positions are unknown"),
        ("credit_change_index", "Credit conditions change", "Average NFCICREDIT this quarter − average last quarter", "index points", "NFCICREDIT", "Clearing and Settlement Financial Risks / credit conditions proxy", "National credit environment proxy; not a default probability for any member"),
        ("funding_basis_max_bps", "Funding market stress proxy", "same date SOFR − EFFR, in basis points, quarterly maximum", "basis points", "SOFR and EFFR", "Clearing and Settlement Financial Risks / liquidity conditions proxy", "Market funding spread proxy; not FICC own liquidity shortfall"),
        ("fed_regulatory_announcements", "Regulatory announcement activity", "Number of bcreg + enforcement announcements in the official archive", "headlines per quarter", "Federal Reserve press archives", "Legal and Regulatory Compliance / external communication proxy", "Includes announcements unrelated to DTCC; the count is not severity, compliance cost or number of confirmed events"),
        ("fed_monetary_announcements", "Monetary policy announcement activity", "Number of monetary announcements in the official archive", "headlines per quarter", "Federal Reserve press archives", "Strategic / external policy communication proxy", "Includes policy and facility announcements; cannot be read as the number of rate hikes or policy-tightening intensity"),
    ]
    pd.DataFrame(dictionary, columns=["feature", "Name", "definition", "units", "source", "taxonomy_related_scope", "interpretation_limit"]).to_csv(ROOT / "data/risk_proxy_dictionary.csv", index=False)
    business_definitions = [
        ("revenue_usd", "Total revenues", "reported quarter or full year minus nine-month YTD", "USD"),
        ("expenses_usd", "Total expenses", "reported quarter or full year minus nine-month YTD", "USD"),
        ("operating_income_usd", "Total operating income", "revenue minus operating expenses, not net income", "USD"),
        ("net_income_usd", "Net income / loss", "includes non-operating items and taxes", "USD"),
        ("operating_margin_pct", "Operating profit margin", "100 × operating_income / revenue", "percent"),
        ("net_margin_pct", "Net profit margin", "100 × net_income / revenue", "percent"),
        ("revenue_growth_pct", "Quarterly revenue growth", "100 × (revenue[q] / revenue[q−1] − 1)", "percent QoQ"),
        ("operating_margin_change_pp", "Quarterly operating margin change", "operating_margin_pct[q] − operating_margin_pct[q−1]", "percentage points"),
        ("net_margin_change_pp", "Quarterly net margin change", "net_margin_pct[q] − net_margin_pct[q−1]", "percentage points"),
        ("daily_notional_growth_pct", "Quarterly daily clearing notional growth", "100 × (daily_notional[q] / daily_notional[q−1] − 1)", "percent QoQ"),
        ("daily_sides_growth_pct", "Quarterly daily clearing sides growth", "100 × (daily_sides[q] / daily_sides[q−1] − 1)", "percent QoQ"),
        ("target_lag1", "Previous quarter of the same target", "only this control is median-imputed within each training fold, with missingness indicator", "same unit as target"),
    ]
    pd.DataFrame(business_definitions, columns=["field", "meaning", "calculation", "units"]).to_csv(ROOT / "data/business_metric_dictionary.csv", index=False)
    correlations = associations.sort_values("abs_spearman", ascending=False).head(6)
    labels = {"revenue_growth_pct": "Revenue QoQ growth", "operating_margin_change_pp": "Operating margin QoQ change",
              "net_margin_change_pp": "Net margin QoQ change", "daily_notional_growth_pct": "Daily average cleared amount QoQ growth", "daily_sides_growth_pct": "Daily average cleared sides QoQ growth"}
    leaders = pd.DataFrame([{"Business scope": r.entity, "Business indicator": labels[r.metric], "Risk proxy": CHINESE_RISK_LABELS[r.risk_feature],
                             "Quarters": r.n_quarters, "Spearman ρ": f"{r.spearman_rho:+.3f}", "Pearson r": f"{r.pearson_r:+.3f}"}
                            for _, r in correlations.iterrows()])
    result_table = pd.DataFrame([{"Business scope": r.entity, "Business indicator": labels[r.metric], "Train/test quarters": f"{r.train_n}/{r.test_n}",
                                "Tests MAE": f"{r.test_mae:.2f}", "Error reduced after adding risk": f"{r.mae_improvement_vs_controls_pct:+.1f}%"}
                               for _, r in models[models.model == "controls_plus_risks"].iterrows()])
    report = f"""# Association analysis of risk types and business indicators

Data collection date: 2026-10-05. Business data runs through 2026Q2 at the latest. This analysis answers‘how different kinds of risk environment move together with business indicators’.

Completed 6 risk proxies × 13 business indicator series, 78 association analyses in total, and trained 13 Ridge models compared against a baseline of quarterly seasonality and the prior-quarter indicator.
Some same-direction or opposite-direction relationships are observed, but none passed the exploratory 5% multiple-comparison test. Of the 13 models,{summary['risk_models_beating_controls_on_test_mae']} had lower hold-out MAE after adding risk. The test period has only 2–4 quarters, so stable explanatory power cannot yet be shown.

## Main observations

{markdown_table(leaders)}

Spearman ρ compares same-direction relationships in ranking, and Pearson r compares linear relationships. A positive value means business change is usually higher when the risk proxy is higher, and a negative value usually lower. Correlation coefficients are not risk probabilities or causal impact shares.

GSD The same-direction relationship between clearing volume growth and volatility change merits further checking. The correlation between FICC revenue growth and the funding spread is influenced by 2020: excluding 2020, Pearson r falls from about 0.50 to about 0.22. More clearing volume or revenue may also come with higher workload and risk exposure, so clearing cannot be judged safer on this basis.

Revenue is also affected by fee policy, member refunds and one-time rebates, which the model does not control separately. For example, the NSCC 2021 report disclosed a rebate that year of 7,500 thousand US dollars, and the FICC 2020 report disclosed a one-time 2019 rebate of 2,600 thousand US dollars (physical page 10 of both annual reports). Revenue swings therefore cannot all be attributed to external risk.

## Which data was used

- 65 FICC, NSCC and DTC financial reports, extracting {quality['business_quarter_rows']} company-quarter records. FICC covers 27 quarters from 2019Q4–2026Q2, DTC 25 and NSCC 23.
- FICC/GSD, FICC/MBSD activity data for 2020Q4–2026Q2, 23 quarters in total. Sides count trade parties and are not trade counts; daily notional is the daily average cleared notional, not revenue.
- 6 FRED risk series, {quality['risk_observations']:,} date/series records in total (including holiday missing values). VIX, Treasury yields and funding rates are daily; credit conditions are weekly.
- 2019–2026 years of the official Federal Reserve archive {quality['historical_fed_headlines']:,} valid announcement titles, plus the original 75 news items, keeping after deduplication {quality['all_unique_news_documents']:,} news evidence items. Announcement counts in the historical models use only the Federal Reserve as a source.

Company financials cover FICC and the ECS-related NSCC and DTC. NSCC also includes wealth management and other activities, and DTC includes asset services and others; neither is standalone ECS segment performance. The other eight kickoff business lines lack enough historical quantitative data, and no results were invented for them in this run.

## Meaning of the risk indicators

{markdown_table(pd.DataFrame([{'Risk proxy': r[1], 'Calculation': r[2], 'Unit': r[3]} for r in dictionary]))}

Market volatility, rates, credit and funding conditions are proxies for the external financial environment. They can be associated with clearing and settlement financial risk in the project taxonomy but cannot replace member position, margin coverage, default or liquidity shortfall data.
Regulatory/monetary policy announcements only measure communication activity; their direction, relevance or severity is not judged. News stays unreviewed, and the model does not treat keyword candidate classifications as correct risk labels.

## Which data problems were handled

- Original financial report amounts are in thousands of US dollars and converted to dollars. Three-month and cumulative six/nine-month values are stored separately. Q4 is derived when needed as full year minus the first three quarters cumulative, keeping the formula, file, page and source link.
- 164 direct quarterly values were checked against cumulative derivations, with a maximum difference of 1,000 US dollars (original thousand-dollar precision); no conflict beyond that precision.
- DTC 2022Q4, NSCC 2020Q3/2020Q4/2025Q4 lack recoverable data and stay missing. Quarter-on-quarter changes and prior-quarter controls first complete the calendar index, to avoid mistaking a change across two quarters for a quarter-on-quarter change.
- 2021Q3 GSD/MBSD XLSX amounts were not entered in US dollars. The matching PDF confirms the values are in US dollar millions; they were restored to the original unit and the evidence recorded.
- 2022Q3 GSD/MBSD amounts show an unconfirmable magnitude problem in both XLSX and PDF, so the amount observations are excluded. The 2022Q3/2022Q4 amount QoQ values are therefore missing; the sides count series is unaffected.
- 2024Q4 has no XLSX; GSD/MBSD data recovered from page 23 of the PDF; amounts keep the original rounding precision in US dollar millions.
- NSCC OTC/Exchange notes change over historical periods; both types of original data are kept and excluded from clearing activity modelling, not added together.
- PQD Full-year financials disclosed repeatedly and rolling 12-month incident counts are not used as independent quarterly targets.

## How machine learning tests associations

Each company/indicator is modelled separately, with quarters as independent time samples; the same quarter across companies is not treated as additional independent time observations.
Business targets are revenue QoQ growth, operating margin change and net margin change; GSD/MBSD additionally study QoQ growth of daily average cleared amount and sides.

The model is Ridge, a regularized linear regression, suited to small samples with possibly correlated risk indicators.
‘Baseline’includes quarterly seasonality and the prior-quarter business change;‘With risk’adds the six risk proxies to the baseline.
Only missing prior-quarter controls use the training-set median, with a missing flag; real business targets and risk observations are not fabricated.

Training ends no later than 2025Q2. Within the training period, four calendar-ordered validation windows choose the regularization strength (1, 10, 100). 2025Q3–2026Q2 is held out for the final comparison. Standardization and medians are computed only on each training set.

{markdown_table(result_table)}

MAE is mean absolute error. Read errors for revenue and clearing volume targets as‘growth-rate percentage points’and for margin changes as‘margin percentage points’.‘Error reduced after adding risk’Positive means improvement and negative means higher error; MAE cannot be compared directly across different units.
NSCC only the two hold-out quarters 2025Q3 and 2026Q2 allow a QoQ calculation, so the related test is especially weak.

Descriptive associations use all available quarters; the test period took no part in choosing model parameters or hyperparameters. The statistics table also lists 95% four-quarter block resampling intervals, quarter/trend-adjusted correlations, leave-one-year-out sensitivity and an exploratory circular time-shift test.
The circular shift test relies on time stability, while these years saw regime and market changes, so p/q values are only exploratory references; resampling intervals are also not causal intervals or adjusted for multiple comparisons.

## Conclusions currently usable for the project

The relationships between GSD activity and market volatility and between FICC revenue and funding conditions can be listed as business association leads for review. The analysis cannot output‘how much business loss a news item caused’,‘what a business line risk probability is’or risk scores for all ten business lines.
The data is the latest historical vintage downloaded today; credit-condition history may be revised and business comparison columns may also be later disclosures. This is therefore a historical same-quarter association experiment, not yet validated as a forecast run on information known at the time.

The most valuable next data: human review of event-level business relevance and risk classification, clear effective dates/severity, and monthly or weekly business targets such as clearing fails, margin needs, liquidity shortfalls, system outages and regulatory remediation costs. Keep unknowns with real dates, and never record uncollected information as‘no risk’. Historical quarterly financials cannot support a weekly risk model.

## Open results and rerun

- `Risk_Business_Associations.ipynb`: the executed full analysis, with charts and results.
- `Risk_Business_Associations.html`: a preview of the same notebook that opens without installing Python.
- `results/risk_business_associations.csv`: 78 associations, quarter counts, uncertainty and sensitivity.
- `results/model_comparison.csv` and `results/holdout_predictions.csv`: model comparison and quarter-by-quarter actual/estimated values.
- `data/business_metric_provenance.csv`: source and derivation of each financial value.
- `data/risk_proxy_dictionary.csv`: definitions and interpretation limits of the six risk proxies.
- `raw/`: original public reports, market data and announcement archives used.

Python 3.12 environment, run in this folder:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python src/prepare_data.py
.venv/bin/python src/analyze.py
.venv/bin/python src/build_delivery.py
.venv/bin/python src/validate_delivery.py
```

These commands recompute from the collected snapshot in this package and do not automatically splice future data into the historical experiment. The model `.joblib` loads only trusted files from this package. All work was done locally; no DevX cloud resources were created.

## Sources and attribution

Financial/PQD original material: [DTCC Financial Statements](https://www.dtcc.com/legal/financial-statements), [DTCC Policy and Compliance](https://www.dtcc.com/legal/policy-and-compliance). Specific download URLs and file hashes are in the original source manifest.

- CBOE, CBOE Volatility Index: VIX [VIXCLS], obtained from [FRED](https://fred.stlouisfed.org/series/VIXCLS).
- Board of Governors of the Federal Reserve System (US), Market Yield on U.S. Treasury Securities at 10-Year [DGS10] / 2-Year [DGS2], obtained from [FRED DGS10](https://fred.stlouisfed.org/series/DGS10) and [FRED DGS2](https://fred.stlouisfed.org/series/DGS2).
- Federal Reserve Bank of New York, Secured Overnight Financing Rate [SOFR] and Effective Federal Funds Rate [EFFR], obtained from [FRED SOFR](https://fred.stlouisfed.org/series/SOFR) and [FRED EFFR](https://fred.stlouisfed.org/series/EFFR).
- Federal Reserve Bank of Chicago, Chicago Fed National Financial Conditions Credit Subindex [NFCICREDIT], obtained from [FRED](https://fred.stlouisfed.org/series/NFCICREDIT). All FRED sources above are distributed by the Federal Reserve Bank of St. Louis; collection date 2026-10-05.
- Board of Governors of the Federal Reserve System, [official historical announcements](https://www.federalreserve.gov/newsevents/pressreleases.htm), collection date 2026-10-05. Titles are used for counts and are not interpreted as all real events or DTCC-specific risk.
- Methods: [scikit-learn guidance on data leakage](https://scikit-learn.org/stable/common_pitfalls.html), [Ridge documentation](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html).

This package is a private academic analysis delivery; public sources keep their attribution and license requirements, and nothing was published publicly.
"""
    (ROOT / "Analysis_Results_and_Usage_Guide_EN.md").write_text(report)


def build_notebook(quality, summary, associations, metrics):
    cells = []
    md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
    cells.append(md("# Risk and business indicator association analysis\n# Risk types and business metric associations\n\nPublic-source Capstone experiment. Collected **2026-10-05**. Business reports through **2026Q2**."))
    gsd = associations[(associations.entity == "FICC/GSD") & (associations.metric == "daily_sides_growth_pct") & (associations.risk_feature == "vix_change_pct")].iloc[0]
    ficc = associations[(associations.entity == "FICC") & (associations.metric == "revenue_growth_pct") & (associations.risk_feature == "funding_basis_max_bps")].iloc[0]
    cells.append(md(f"""## tl;dr

Completed **6 risk proxies × 13 business indicator series = 78 associations** and **13 Ridge machine-learning comparisons**.

- GSD Cleared sides quarter-on-quarter growth vs market volatility change:Spearman ρ = **{gsd.spearman_rho:+.3f}**,n = **{gsd.n_quarters}**.
- FICC Revenue quarter-on-quarter growth vs funding spread proxy:Spearman ρ = **{ficc.spearman_rho:+.3f}**,n = **{ficc.n_quarters}**. Excluding 2020, Pearson r falls from **{ficc.pearson_r:.3f}** to **{ficc.excluding_2020_pearson_r:.3f}**.
- **0/78** passed the exploratory 5% FDR multiple-comparison test. In the 2025Q3–2026Q2 test period, only **{summary['risk_models_beating_controls_on_test_mae']}/13** models had lower error after adding risk; there is no evidence of stable effectiveness yet.

These are association leads to be verified. They do not represent risk probabilities, causal losses or clearing safety ratings. Revenue is also affected by fees, refunds and rebates, which the current model does not control for separately. Only FICC and the ECS-related NSCC/DTC legal entities are covered; this cannot replace analysis of all ten business lines."""))
    cells.append(md("""## Context & Methods

User goal: **associations between different types of risk and business indicators**.
Financial risk conditions use VIX, Treasury yields, Chicago Fed credit conditions and the SOFR/EFFR funding spread; regulation and monetary policy use Federal Reserve announcement counts.

### Key Assumptions

1. Each quarter is one time observation, and each entity is analyzed separately. Quarter-on-quarter changes reduce spurious correlation from level trends, and quarter/trend-adjusted correlations are kept as a sensitivity comparison.
2. Financial source amounts are in thousands of US dollars and converted to dollars. Q4 uses full year minus nine months when needed; quarter-on-quarter changes first align a complete quarterly calendar.
3. Announcement counts are communication activity, not counts of confirmed risk events, severity or policy-tightening labels.
4. The current-vintage historical data can be used for retrospective association, not yet for forecasting with information known at the time. Unlabelled news cannot be used to train a real risk-severity model.
5. Baseline = prior-quarter business change + seasonal controls; the incremental model adds six risk proxies. Ridge strength is validated by calendar within the training period, and standardization and median imputation are fitted only on training data. Business fees, refunds, rebates and structural changes are not yet controlled separately.
6. Only missing prior-quarter controls are imputed and flagged; missing business targets or risk observations are not fabricated. The questionable 2022Q3 GSD/MBSD cleared amounts are excluded.

Definitions and scope limits for each risk are in the table below."""))
    cells.append(md("### 1. Setup / Load the analysis environment"))
    cells.append(code("""from pathlib import Path
import sys, json, importlib.metadata
import numpy as np
import pandas as pd
from IPython.display import display
import matplotlib.pyplot as plt

ROOT = Path.cwd()
if not (ROOT / 'src' / 'analyze.py').exists():
    ROOT = ROOT / 'risk_business_ml'
assert (ROOT / 'src' / 'analyze.py').exists(), 'Open this notebook from its extracted project directory.'
sys.path.insert(0, str(ROOT / 'src'))
from analyze import association_analysis, fit_models, RISK_FEATURES
from presentation import correlation_heatmap, association_uncertainty, model_comparison, ficc_holdout, source_coverage, scatter_examples
get_ipython().run_line_magic('matplotlib', 'inline')
pd.set_option('display.max_colwidth', 55)
pd.set_option('display.precision', 3)
display(pd.DataFrame({'package': ['Python', 'numpy', 'pandas', 'scikit-learn'],
                     'version': [sys.version.split()[0], *[importlib.metadata.version(n) for n in ['numpy', 'pandas', 'scikit-learn']]]}))"""))
    cells.append(code("""risk_definitions = pd.read_csv(ROOT / 'data/risk_proxy_dictionary.csv')
display(risk_definitions[['feature', 'Name', 'definition', 'units']])"""))
    cells.append(md("""## Data

Uses **65** financial reports, **22** PQD XLSX files and PDFs used to check units and recover missing quarters; original files, source links, file hashes and page numbers are kept.
Risk data is **6** historical market series and **1,206** historical Federal Reserve announcement titles. The original **75** news items remain unreviewed evidence and, given limited historical coverage, were not assembled into supposedly complete quarterly counts.

### 2. Load and verify prepared inputs / Data coverage"""))
    cells.append(code("""quality = json.loads((ROOT / 'data/data_quality_summary.json').read_text())
financial = pd.read_csv(ROOT / 'data/business_quarterly_financials.csv')
panel = pd.read_csv(ROOT / 'data/analysis_panel.csv')
assert not financial.duplicated(['entity', 'quarter']).any()
assert not panel.duplicated(['entity', 'metric', 'quarter']).any()
display(pd.DataFrame(quality['financial_coverage']))
display(panel.groupby(['entity', 'metric']).target.agg(['count', 'min', 'max']).reset_index())"""))
    cells.append(code("""fig = source_coverage(financial)
display(fig)
plt.close(fig)"""))
    cells.append(md("NSCC also has wealth management and other activities, and DTC has asset services and other activities; all amounts in the chart are legal-entity financials. Missing quarters are shown as gaps; business amounts are not carried forward."))
    cells.append(md("### 3. Inspect source issues / Unit checks and missing-data handling"))
    cells.append(code("""issues = pd.DataFrame(json.loads((ROOT / 'data/pqd_source_quality_issues.json').read_text()))
display(issues[['quarter', 'division', 'original_xlsx_value', 'pdf_value_in_usd', 'action']])
reconciliation = pd.read_csv(ROOT / 'data/financial_reconciliations.csv')
assert reconciliation.difference_usd.abs().max() <= 1000
display(pd.DataFrame({'check': ['Financial three-month vs cumulative reconciliations', 'Largest rounding difference (USD)'],
                      'value': [len(reconciliation), reconciliation.difference_usd.abs().max()]}))"""))
    cells.append(md("2021Q3 XLSX amounts were recovered using the US-dollar-million units in the PDF; the two 2022Q3 formats still cannot confirm each other, so those amounts are excluded. 2024Q4 is filled with the rounded amounts from the original PDF. PQD full-year revenue/profit and rolling 12-month incident counts are not used as quarterly targets."))
    cells.append(md("""## Results

### 4. Recompute associations / Recompute associations

For each company/indicator, same-quarter risk and business changes are compared. Reported: Spearman and Pearson, 95% four-quarter block-resampling intervals (2,000 draws), sensitivity after dropping a year, and quarter/trend-adjusted Pearson.
The circular time-shift test tries to keep the time structure of the risk series, but its stability assumption is not guaranteed. p/q values are exploratory references; failing a test does not prove there is no association."""))
    cells.append(code("""associations = association_analysis(panel)
assert len(associations) == 78
leaders = associations.sort_values('abs_spearman', ascending=False).head(6)
display(leaders[['entity', 'metric', 'risk_label', 'n_quarters', 'spearman_rho', 'pearson_r',
                 'season_trend_adjusted_pearson_r', 'fdr_q_exploratory']])"""))
    cells.append(code("""fig = correlation_heatmap(associations)
display(fig)
plt.close(fig)"""))
    cells.append(md("This chart shows direction and strength of associations; it is not a loss heat map or risk score. Volume growth may mean more clearing activity or more operational load. None of the 78 comparisons passed exploratory FDR 5%."))
    cells.append(code("""fig = association_uncertainty(associations)
display(fig)
plt.close(fig)"""))
    cells.append(md("The chart above picks six items by absolute Spearman for description only. Intervals are for Pearson and are not adjusted for selection or multiple comparisons; an interval not crossing zero must not be treated as a confirmed effect."))
    cells.append(code("""fig = scatter_examples(panel)
display(fig)
plt.close(fig)"""))
    cells.append(md("Each point is one quarter. The correlation between funding spread and revenue is heavily influenced by 2020; the funding spread itself also cannot replace FICC liquidity shortfall. The NSCC 2021 rebate was 7,500 thousand US dollars, and FICC disclosed a one-time 2019 rebate of 2,600 thousand US dollars (physical page 10 of the annual report), showing revenue is also affected by fee/refund policy."))
    cells.append(md("""### 5. Refit ML models / Retrain the machine-learning models

Training ends **2025Q2**; internal validation windows are 2023Q3–Q4, 2024Q1–Q2, 2024Q3–Q4 and 2025Q1–Q2. Each validation trains only on earlier quarters.
Final hold-out **2025Q3–2026Q2**. NSCC has only **2025Q3 and 2026Q2** as quarters where quarter-on-quarter change can be computed; missing revenue was not fabricated.
The hold-out period was not used for hyperparameter selection. What is evaluated is the historical same-quarter mapping; a quarter risk value feeds into the same-quarter business change, not a next-quarter forecast."""))
    cells.append(code("""models = fit_models(panel)
risk_models = models[models.model == 'controls_plus_risks']
display(risk_models[['entity', 'metric', 'train_n', 'test_n', 'cv_selected_alpha',
                     'test_mae', 'test_r2', 'mae_improvement_vs_controls_pct']])
print('Models with lower test MAE after adding risks:', int((risk_models.mae_improvement_vs_controls_pct > 0).sum()), '/', len(risk_models))"""))
    cells.append(code("""fig = model_comparison(models)
display(fig)
plt.close(fig)"""))
    cells.append(md("Positive values mean lower error after adding risk; negative values mean higher error. Improvement is mainly in some FICC clearing activity series, and there are very few test quarters; the model cannot be claimed to beat the baseline consistently. Margin and growth targets have different units, so MAE should not be added across targets."))
    cells.append(code("""predictions = pd.read_csv(ROOT / 'results/holdout_predictions.csv')
fig = ficc_holdout(predictions)
display(fig)
plt.close(fig)"""))
    cells.append(md("### 6. Inspect conditional coefficients / Coefficients controlling for other variables"))
    cells.append(code("""coefficients = pd.read_csv(ROOT / 'results/ridge_conditional_coefficients.csv')
ficc_revenue_coefficients = coefficients[(coefficients.entity == 'FICC') &
                                       (coefficients.metric == 'revenue_growth_pct') &
                                       (coefficients.feature_kind == 'risk_proxy')]
display(ficc_revenue_coefficients[['feature', 'conditional_coefficient_per_training_sd',
                                   'coefficient_per_raw_unit', 'selected_alpha']])"""))
    cells.append(md("A coefficient is the incremental business change the model maps when a risk proxy rises by one training-period standard deviation, holding other variables constant. Regularization shrinks coefficients. With very few samples and correlated variables, coefficients are not causal effects or risk probabilities."))
    cells.append(md("""## Takeaways

1. A rerunnable pipeline for data preparation, association analysis and Ridge training has been built, and the original public evidence and definition issues are kept.
2. GSD activity vs volatility change and FICC revenue vs funding conditions can serve as leads for human review. Most models did not improve after adding risk; current evidence is insufficient to output credible risk losses or scores.
3. Monthly/weekly machine learning needs business indicators at the same frequency; current quarterly financials cannot create more independent samples. Cybersecurity, business continuity, third-party, data management and operational events need real event review and business outcome labels.
4. The other eight business lines and a standalone ECS segment still lack target data. Recommended: obtain business relevance, severity, effective dates and more direct risk targets such as clearing fails, margin, liquidity and outages.

Full fields and sources are in `data/`,`raw/` and the Analysis Results and Usage Guide. All collection and computation for this run was done locally."""))
    cells.append(md("""### Source attribution and methodology

Collected 2026-10-05. [DTCC Financial Statements](https://www.dtcc.com/legal/financial-statements), [DTCC Policy and Compliance](https://www.dtcc.com/legal/policy-and-compliance).

FRED distributes these original providers' series: CBOE [VIXCLS](https://fred.stlouisfed.org/series/VIXCLS); Board of Governors of the Federal Reserve System [DGS10](https://fred.stlouisfed.org/series/DGS10) and [DGS2](https://fred.stlouisfed.org/series/DGS2); Federal Reserve Bank of New York [SOFR](https://fred.stlouisfed.org/series/SOFR) and [EFFR](https://fred.stlouisfed.org/series/EFFR); Federal Reserve Bank of Chicago [NFCICREDIT](https://fred.stlouisfed.org/series/NFCICREDIT). Retrieved from FRED, Federal Reserve Bank of St. Louis. Source ownership and citation requirements remain applicable.

Historical announcement counts: Board of Governors of the Federal Reserve System [press release archives](https://www.federalreserve.gov/newsevents/pressreleases.htm). Original multi-agency feed evidence remains unreviewed.

Implementation: [scikit-learn Ridge](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html) and [data leakage guidance](https://scikit-learn.org/stable/common_pitfalls.html). Exact download URLs, hashes, dates, source files and PDF pages are preserved in the accompanying manifests."""))
    notebook = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"display_name": "Python 3 (Capstone)", "language": "python", "name": "python3"},
                                                      "language_info": {"name": "python", "version": "3.12"}})
    nbf.validate(notebook)
    path = ROOT / "Risk_Business_Associations.ipynb"
    nbf.write(notebook, path)
    # A temporary explicit kernel spec ensures a fresh kernel uses this exact
    # interpreter, without registering anything in the user's global settings.
    with tempfile.TemporaryDirectory(prefix="capstone-kernel-") as kernel_dir:
        spec = Path(kernel_dir) / "capstone"
        spec.mkdir()
        (spec / "kernel.json").write_text(json.dumps({"argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
                                                       "display_name": "Capstone analysis", "language": "python"}))
        manager = KernelManager(kernel_name="capstone", ip="127.0.0.1", kernel_spec_manager=KernelSpecManager(kernel_dirs=[kernel_dir]))
        for cache_path in [".cache/matplotlib", ".cache/ipython", ".cache/jupyter"]:
            (ROOT / cache_path).mkdir(parents=True, exist_ok=True)
        os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".cache/matplotlib"))
        os.environ.setdefault("IPYTHONDIR", str(ROOT / ".cache/ipython"))
        os.environ.setdefault("JUPYTER_RUNTIME_DIR", str(ROOT / ".cache/jupyter"))
        client = NotebookClient(notebook, km=manager, timeout=180, startup_timeout=30, resources={"metadata": {"path": str(ROOT)}})
        try:
            client.execute()
        finally:
            if manager.has_kernel:
                manager.shutdown_kernel(now=True)
    nbf.validate(notebook)
    nbf.write(notebook, path)
    exporter = HTMLExporter(template_name="lab")
    body, _ = exporter.from_notebook_node(notebook)
    (ROOT / "Risk_Business_Associations.html").write_text(body)
    print(json.dumps({"notebook": str(path), "executed_cells": sum(c.cell_type == "code" for c in notebook.cells),
                      "figure_outputs": sum(any(m in o.get("data", {}) for m in ["image/png", "image/svg+xml"])
                                            for c in notebook.cells if c.cell_type == "code" for o in c.outputs),
                      "runtime_errors": sum(o.output_type == "error" for c in notebook.cells if c.cell_type == "code" for o in c.outputs)}, indent=2))


def main():
    quality = json.loads((ROOT / "data/data_quality_summary.json").read_text())
    summary = json.loads((ROOT / "results/analysis_summary.json").read_text())
    associations = pd.read_csv(ROOT / "results/risk_business_associations.csv")
    models = pd.read_csv(ROOT / "results/model_comparison.csv")
    guide_and_dictionary(quality, summary, associations, models)
    build_notebook(quality, summary, associations, models)


if __name__ == "__main__":
    main()
