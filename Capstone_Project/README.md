# Capstone_Project — project index

This folder holds all of the project's code, data, research and reports. Start with the [repository README](../README.md) for the overview, architecture and setup; use this page to find a specific workstream.

**[Transmission Chain Board](TRANSMISSION_CHAIN_INDEX.md)** — one page that links chain definitions, test results, data gaps, the database and weekly scoring.

## Production pipeline (what runs every week)

| Area | Location | What it contains |
|---|---|---|
| Weekly news run and classifier | [validation/](validation/) · [LLM_CLASSIFIER.md](validation/LLM_CLASSIFIER.md) | Collection, LLM classification (versioned prompts), review sheets, promotion, narratives, scoring, tests |
| Weekly operating runbook | [data/events/WEEKLY_RUNBOOK.md](data/events/WEEKLY_RUNBOOK.md) | Step-by-step checklist for running and publishing a week |
| Scoring | [results/scoring/](results/scoring/SCORING_SPEC.md) · [v1.3-indicator](results/scoring/v1.3_indicator/SCORING_SPEC_v1.3.md) | Frozen specifications, weekly S × V scores, card registry and history (v1.2 frozen; v1.3-indicator current) |
| Core chain validation | [results/chain_tests/](results/chain_tests/REPORT.md) | Round-1 tests of 10 core FICC/ECS chains, test spec frozen before computation, confidence file and figures |
| Headlines strip | [headlines/](headlines/README.md) | Headline collection, clustering and approval for the dashboard |
| Prediction-market box | [prediction_markets/](prediction_markets/README.md) | Point-in-time Kalshi candidates, market views and tests |
| Pipeline data | [data/](data/) | Event register, review sheets, narratives, Kalshi snapshots, market views, headline data |
| Shared database | [capstone_database/](capstone_database/README.md) | SQLite snapshot, daily collectors, query tools, CSV exports and update logs |

## Research and supporting studies

| Study | Entry point | Notes |
|---|---|---|
| Real-data-first gap revision (Oct 27) | [README](risk_business_ml/synthetic_data_scope_revision_2026_10_27/README.md) · [Results](risk_business_ml/synthetic_data_scope_revision_2026_10_27/RESULTS_EN.md) | 56 chains routed: 9 keep real data, 22 simulate only missing links, 18 candidates, 7 need facts/definitions first |
| Final 16 quarterly vulnerability (V) | [README](risk_business_ml/final16_quarterly_vulnerability_2026_10_27/README.md) | V inputs for the 16 proposed cards: 6 from PQD, 10 from public proxies |
| New reference chain tests (Oct 21) | [Summary](risk_business_ml/new_reference_chain_tests_2026_10_21/Concise_Test_Summary_EN.md) | 31 chains reviewed, status per chain, notebook, 12,714 research records added to the database |
| Candidate chain tests (Oct 16) | [Summary](risk_business_ml/transmission_chain_tests_2026_10_16/Concise_Test_Summary_EN.md) | 22 FICC/ECS candidate chains, statistical and case checks |
| Event and PQD tests | [Results](risk_business_ml/event_vulnerability_tests_2026_10_06/Two_Tests_and_Vulnerability_Framework_Results.md) | Event-window test, PQD correlation test and the shock × vulnerability framework |
| PQD feedback review | [README](risk_business_ml/feedback_revision_report_2026_10_06/README.md) | Supplemental tests separating business responses from buffer adequacy |
| Machine learning and risk associations | [Guide](risk_business_ml/Analysis_Results_and_Usage_Guide_EN.md) | Data, code, notebook, figures and exploratory results |
| Twelve risk families | [README](risk_business_ml/risk_category_expansion/README.md) | Associations across DTCC's 12 risk families |
| Risk monitoring and event transmission | [Guide](risk_business_ml/risk_scores_and_event_case/FICC_ECS_Risk_Monitoring_and_Event_Transmission_Guide.md) | Monitoring table and a historical event walk-through |
| Earlier synthetic simulations (superseded scope) | [Prototypes](risk_business_ml/synthetic_chain_simulations_2026_10_27/README.md) · [Expansion](risk_business_ml/synthetic_chain_expansion_2026_10_27/README.md) | Kept as labelled historical experiments; not evidence of real transmission |
| Ten-business-line data refresh (Oct 14) | [README](data_refresh_2026_10_14/README.md) | Public data, news, business information needs and coverage gaps for all ten lines |
| DTCC public disclosures archive | [public_performance_data/](public_performance_data/2026-10-05/Historical_Materials_Guide.md) | PQD, financial statements, source records |
| First news collector (historical) | [public_news_prototype/](public_news_prototype/README.md) | Five official sources and prototype code |

## Reports and presentation material

| Item | Location |
|---|---|
| Transmission chain catalog v3 (56 chains) | [reports/transmission_chain_alignment_2026_10_21/output/](reports/transmission_chain_alignment_2026_10_21/output/README_v3.md) |
| FICC nine transmission chains | [reports/FICC_Nine_Transmission_Chains.docx](reports/FICC_Nine_Transmission_Chains.docx) |
| End-to-end workflow report and diagram | [reports/workflow_report_2026_10_15/output/](reports/workflow_report_2026_10_15/output/README.md) |
| Ten business lines: data request and evaluation criteria | [reports/DTCC_Ten_Business_Lines_Data_Request_and_Evaluation_Criteria_EN.xlsx](reports/DTCC_Ten_Business_Lines_Data_Request_and_Evaluation_Criteria_EN.xlsx) |
| Pipeline repair record (Nov 9) | [reports/pipeline_repair_2026_11_09/](reports/pipeline_repair_2026_11_09/README.md) |
| Slide 5 speaking script and preview | [reports/Slide5_Speaking_Script.md](reports/Slide5_Speaking_Script.md) |
| Chain hypotheses (FICC v1, ECS v2) | [FICC_Transmission_Chain_Hypotheses_v1_EN.docx](FICC_Transmission_Chain_Hypotheses_v1_EN.docx) · [ECS_Transmission_Chain_Hypotheses_v2.docx](ECS_Transmission_Chain_Hypotheses_v2.docx) |

## Using the shared database

Download **`Capstone_Project_Complete.zip`** from the [data-latest release](https://github.com/BigJayJayHuang/DTCC-External-Risk-Intelligence/releases/tag/data-latest). Everything unpacks into one `Capstone_Project/` folder. Then:

```bash
cd Capstone_Project/capstone_database
python3 query.py              # query the database shipped in the package
python3 download_latest.py    # later: refresh only your local database copy
```

CSV exports are also available in `capstone_database/exports/`.

## Re-running scoring

From `Capstone_Project/`:

- Current scores: `python -m validation.scoring_v1_3 score --week <Monday>`; then rebuild the dashboard file with `python3 ../docs/data/export_risk_output.py`.
- Frozen v1.2 scores: `.venv-validation/bin/python -m validation.scoring --run-date YYYY-MM-DD`.
- SEC downloads (`python -m validation.fetch --source sec_ftd`) need `SEC_USER_AGENT="Organisation contact@email"` in your environment. Do not commit it.

## Boundaries

- The daily database job runs at **22:17 UTC** (18:17 New York in daylight saving time, 17:17 in winter); GitHub may delay scheduled jobs. Quarterly and monthly sources keep their real reporting frequency, and failed sources are logged rather than filled in.
- Historical models and risk-indicator results are exploratory evidence, not validated causal relationships, business exposure, reliable forecasts or calibrated risk scores. The daily workflow updates data only and never retrains historical models.
- Earlier analyses keep their original folder structure, dates and conclusions. [HISTORICAL_FILE_INDEX.json](HISTORICAL_FILE_INDEX.json) records the source path and hash of each copied file, and `PACKAGE_MANIFEST.json` in the complete ZIP records a checksum for every file. Duplicate archives, virtual environments, dependency folders and temporary build files are excluded.
- Sponsor-provided kickoff, requirements and taxonomy documents and full presentation decks are kept outside this public repository.
