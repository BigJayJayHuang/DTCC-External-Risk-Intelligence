# FICC and ECS transmission chain tests

2026-10-16 · 22 candidate chains · Framework S × V with an applicability gate

Start with **[Concise_Test_Summary_EN.md](Concise_Test_Summary_EN.md)**. It separates, chain by chain, the statistical tests completed, the case or descriptive checks, and the tests not yet done.

- [22-chain full status table](results/chain_status_EN.csv)
- [FICC Content for the final summary table](results/FICC_Test_Results_Summary.csv)
- [ECS summary table content](results/ECS_Test_Results_Summary.csv)
- [Reruns executed Notebook](Transmission_Chain_Validation.ipynb)
- [Case evidence](results/case_evidence.json)
- [Data and definitions still missing](data/remaining_data_gaps.csv)

8 chains completed both statistical tests; NSCC-02A and NSCC-03B met the card thresholds. Meeting a threshold is not causal evidence, a reliable risk score or a loss probability. The original candidate files were not modified; copies are in inputs. Contradictory definitions, variants and data not obtained in the source files are all recorded.

## Files

- inputs: supplied candidate DOCX files, frozen market/business/Sponsored inputs, 23 original PQD source files.
- raw: successfully downloaded official public data, including 210 SEC FTD half-month archives. Failed fetches remain in the fetch manifests.
- data: date-aligned features, cell evidence, exact analysis pairs, FTD daily outstanding balances and file coverage.
- results: primary tests, secondary variants, case evidence, per-chain coverage and gaps.
- figures: the inspected quarterly confidence-interval figure embedded in the notebook.
- src: collection, extraction, computation, summary and notebook scripts.

The existing daily market snapshot retains its individual source cutoffs (generally Oct 9 or Oct 13). New-source cutoffs differ; see run_manifest.json and fetch manifests. PQD outcomes end in2026Q2. No historical model retraining or final risk-score calibration was performed.

New sources are currently stored in this test package; connecting them to the shared database and daily update job is still to be done.No GitHub publication was performed for this run.

## Reproduce offline

Use Python 3.12 and the packages in requirements.txt. Exact versions used are recorded in environment_versions.json.

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python src/run_numeric_tests.py
.venv/bin/python src/fit_equity_ftd.py
.venv/bin/python src/build_summary.py
.venv/bin/python src/execute_notebook.py
```

These commands use saved inputs without network requests. `src/analyze_ftd.py` additionally rebuilds daily balances from the210raw archives. `src/extract_fed_rates.py` rebuilds the selected Federal Reserve rate series from the original XML archives. `src/extract_pqd_additions.py` rebuilds22XLSX-source cell-evidence extracts; the2024Q4PDF text is retained separately and was not forced into entity-level fields.

The executed notebook has7code cells with zero error outputs. The full-size embedded chart was visually inspected. Whole-page HTML inspection was blocked by the browser's file-protocol policy, so it is not claimed as visually verified. See delivery_checks.json.

Technical processing repairs are logged separately from analytical choices. The rejected early FTD half-month-boundary result in diagnostics is superseded and must not be used; the final calculation preserves actual settlement dates including the15th. No event windows, directions or significance gates were changed because of the numerical results.
