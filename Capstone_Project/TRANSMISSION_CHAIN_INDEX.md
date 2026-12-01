# Transmission Chain Board

Use this board to navigate **definitions → tests → data gaps → database → weekly scoring**. All materials remain inside the `Capstone_Project/` folder; this page only gathers the entry points. Original folders and historical evidence are kept intact.

## Start here

**2026-11-09 collection repair:** [Repair notes and evidence](reports/pipeline_repair_2026_11_09/README.md). Official-news recall, a new CFTC entry point, staged RDS writes, mortgage/Cboe refreshes and honest source-health states. Scores and event sign-offs are unchanged.

**Current model inputs:** [16-card quarterly V entry point](risk_business_ml/final16_quarterly_vulnerability_2026_10_27/README.md) · [Interpretation notes](risk_business_ml/final16_quarterly_vulnerability_2026_10_27/README_EN.md) · [Unified V inputs](risk_business_ml/final16_quarterly_vulnerability_2026_10_27/data/risk_model_v_inputs.csv) · [Driver checks](risk_business_ml/final16_quarterly_vulnerability_2026_10_27/results/v_driver_checks.csv) · [Card ID map](risk_business_ml/final16_quarterly_vulnerability_2026_10_27/results/card_id_map.csv).
16 proposed cards built from 31 component chains, 23 quarters each (2020Q4–2026Q2): 6 use real PQD vulnerability (V) with original missing values kept, and 10 use real public proxy series. The main ranking excludes simulated V. Each row is labelled with its V source tier (`pqd` / `public_proxy` / `simulated` / `none`), with available-date reads and an S×V interface. Historical publication times and data-revision vintages are not verified.

**Historical 56-chain missing-data scope:** [Real-data-first revision](risk_business_ml/synthetic_data_scope_revision_2026_10_27/README.md) · [56-chain source priority](risk_business_ml/synthetic_data_scope_revision_2026_10_27/SOURCE_PRIORITY_EN.md).
9 chains keep real data, 22 may simulate only their missing links, 18 are simulation candidates lacking dedicated data, and 7 first need facts or definitions. Observed data take priority; a weak empirical result is not treated as missing data. The earlier 131 broad hypothetical scenarios are kept as historical program experiments only. The real database, empirical statuses and weekly scores are unchanged.

| Purpose | Open | What it means |
|---|---|---|
| **Findings for the 31 new chains** | [Summary](risk_business_ml/new_reference_chain_tests_2026_10_21/Concise_Test_Summary_EN.md) | 10 partial numerical tests, 4 case/condition reviews, 17 lacking dedicated data; 0 fully validated chains. |
| **Status and missing data by chain** | [CSV](risk_business_ml/new_reference_chain_tests_2026_10_21/results/new_chain_status_EN.csv) | One row per new chain: tests performed, findings and data still required. |
| **Definitions of the 31 new chains** | [Markdown](reports/transmission_chain_alignment_2026_10_21/output/New_Reference_Chains_v3_EN.md) | Mechanisms and candidate indicators for the 31 additions. |
| **Complete v3 catalog** | [Word](reports/transmission_chain_alignment_2026_10_21/output/Transmission_Chains_v3_EN.docx) · [JSON](reports/transmission_chain_alignment_2026_10_21/output/chain_registry_v3.json) | 56 definitions, including reference chains and team extensions. The test results above supersede the catalog's "untested" labels. |
| **Reproducible analysis** | [Executed notebook](risk_business_ml/new_reference_chain_tests_2026_10_21/New_Reference_Chain_Validation.ipynb) · [README](risk_business_ml/new_reference_chain_tests_2026_10_21/README.md) | Calculations, figures and limitations; not a calibrated risk model for the 31 additions. |

## Data and evidence

| Content | Open |
|---|---|
| Database usage and queries | [README](capstone_database/README.md) · [Query program](capstone_database/query.py) · [Research SQL](capstone_database/research_queries.sql) |
| Shared snapshot and current manifest | [SQLite snapshot](capstone_database/data/capstone.sqlite3.gz) · [Checksums, record counts and times](capstone_database/data/snapshot_manifest.json) · [Dataset inventory](capstone_database/exports/dataset_inventory.json) |
| Online/local merge receipts | [GitHub sync receipt](capstone_database/logs/latest_github_sync.json) · [Reviewed batch sync](capstone_database/logs/latest_reviewed_batch_sync.json) |
| Research-data definitions | [Database update note](risk_business_ml/new_reference_chain_tests_2026_10_21/DATABASE_UPDATE.md) · [Import receipt](risk_business_ml/new_reference_chain_tests_2026_10_21/results/database_import_receipt.json) · [Repeat-import check](risk_business_ml/new_reference_chain_tests_2026_10_21/results/database_repeat_import_check.json) |
| Sources and checks | [Source register](risk_business_ml/new_reference_chain_tests_2026_10_21/results/source_register.json) · [Fetch manifest](risk_business_ml/new_reference_chain_tests_2026_10_21/fetch_manifest.json) · [Unit reconciliation](risk_business_ml/new_reference_chain_tests_2026_10_21/data_quality_amendment.json) · [Delivery checks](risk_business_ml/new_reference_chain_tests_2026_10_21/results/delivery_checks.json) |
| Analysis inputs and code | [Paired data with cell and page evidence](risk_business_ml/new_reference_chain_tests_2026_10_21/data/) · [Public raw responses](risk_business_ml/new_reference_chain_tests_2026_10_21/raw/) · [Scripts](risk_business_ml/new_reference_chain_tests_2026_10_21/src/) |

Read record counts, source cut-offs and release versions from the manifests and logs. New research inputs are integrated as frozen batches; the daily collector refreshes only enabled sources, and database updates do not recompute historical studies automatically.

## Historical tests and team scoring

| Workstream | Open | Keep separate because |
|---|---|---|
| **Earlier 22 candidate-chain tests** | [Summary](risk_business_ml/transmission_chain_tests_2026_10_16/Concise_Test_Summary_EN.md) · [Notebook](risk_business_ml/transmission_chain_tests_2026_10_16/Transmission_Chain_Validation.ipynb) | Legacy definitions and results; they do not validate the 31 additions. |
| **Tests of the 10 core chains** | [Report](results/chain_tests/REPORT.md) · [Test spec](results/chain_tests/TEST_SPEC.md) · [Confidence](results/chain_tests/chain_confidence.json) | A separate core set with its own sign-offs, versions and confidence. |
| **Weekly scoring v1.2** | [Scoring spec](results/scoring/SCORING_SPEC.md) · [Latest output](results/scoring/weekly_scores.json) · [History](results/scoring/weekly_scores_history.csv) · [Code](validation/scoring.py) | Rule-based scores for the core set; not evidence that all 31 additions are integrated or validated. |

**Identify chains by catalog/batch version plus chain ID; never join these workstreams on a bare `chain_id`.** The 10 core chains and the expanded v3 catalog can reuse IDs with different mechanisms, outcomes or test specifications. Each directory keeps its own models and results; the new tests do not override the v1.2 scores. Associations and rule-based scores are not causal proof, loss probabilities or calibrated risk scores.
