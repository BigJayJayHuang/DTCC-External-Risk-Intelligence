# New reference chain tests

2026-10-21. Start with **[Concise_Test_Summary_EN.md](Concise_Test_Summary_EN.md)**.
All 31 chains were reviewed: 10 received partial numerical diagnostics, 4 case/condition reviews,
and 17 remain unrun for lack of specific data. No new chain is fully validated.
The original 25 definitions, 22 old mappings and historical results are unchanged. The new tests do not calibrate risk scores or prove causation.

## Layout

The folder root contains the summary, an executed notebook and an updated catalog view.
`results/` holds all 31 statuses, statistics and provenance; `data/` exact pairs and cell/page
evidence; `inputs/` frozen source data; `raw/` public downloads; `src/` runnable scripts.
The earlier catalog is a definition snapshot; use `chain_registry_v3_with_test_status.json` for the review status.

New public inputs were also stored in the project database: 12,714 additional
records, 55,436 in total. See **[DATABASE_UPDATE.md](DATABASE_UPDATE.md)** for dataset counts, provenance,
SQL examples and the difference between this batch import and the daily collectors.

## Offline reproduction

Use Python 3.12+ with `requirements.txt` (the analysis itself ran on Python 3.13).

```bash
python3 src/run_tests.py
python3 src/build_delivery.py
python3 src/make_notebook.py
```

The executed notebook also reruns the calculations offline. To rebuild the financial source
reconciliation separately, install pypdf and run `python3 src/extract_financial_guarantees.py`.
Optional live collection is in `src/collect_sources.py`; it is not needed for offline reruns.
`prepare_plan.py` was used only to freeze inputs from the original workspace.

Do not overwrite the original October 16 tests or infer a pass from matching IDs.
Review `data_quality_amendment.json` before using PQD 23.2.1. Historical rule versions,
publication lags, quarterly revision vintages and service-specific outcome gaps remain limits.
