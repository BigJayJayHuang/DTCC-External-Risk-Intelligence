> **Scope corrected (2026-10-27):** This is an earlier, broad hypothetical batch, not the current missing-data-only study. Observed fields must never be replaced by generated values. Use the [real-data-first revision](../synthetic_data_scope_revision_2026_10_27/README.md) and its 56-chain step-level ledger instead; the original numbers are kept only as historical implementation experiments.

# Expanded synthetic chain models

**SIMULATED ONLY.** This batch adds 19 mechanism prototypes for 20 catalog chains. Together with the earlier 3 prototypes, there are 22 mechanisms and 131 scenarios. Among the 56 catalog chains, 24 have partial mechanism simulations, 2 have generic outage contexts only, and 30 have no dedicated simulation. These are coverage counts, not empirical validation counts. All original empirical statuses are kept, and nothing is connected to the real database or team scoring.

Start with **[Results](RESULTS_EN.md)**, then the **[56-chain coverage ledger](CHAIN_COVERAGE_EN.md)**. The [original DTC/EPN/TBA study](../synthetic_chain_simulations_2026_10_27/README.md) remains intact.

| Folder | Contents |
|---|---|
| `src/` | Three engines containing 19 distinct mechanisms; runner, independent replay audits, figures and packaging. |
| `config/` | Configurations, seed and engine/runner/source hashes frozen before calculation. |
| `inputs/` | Exact v3 catalog, prior-status snapshots, qualitative source references and original-artifact protection hashes. |
| `data/` | Labelled synthetic CSVs and an isolated SQLite database; a compressed snapshot supports portable restoration. |
| `results/` | Scenarios, comparisons, chain coverage, assumptions, unit-test and independent-audit receipts. |
| `figures/` | Exported figures; each panel has its own measure and scale. |

## Reproduce

Python 3.12+ with the versions in `requirements.txt`. From this folder:

```bash
python3 -m unittest discover -s tests -v
python3 src/run_expansion.py --seed 20261027 --replications 100
python3 src/build_outputs.py
python3 src/audit_margin.py
python3 src/audit_default.py
python3 src/audit_operations.py
python3 src/verify_outputs.py
python3 src/package_delivery.py
python3 src/query_store.py
```

An engine/config/source change produces a new simulation ID. Identical immutable batches do not create duplicate rows. Generated data carry `source_type=synthetic`, `empirical_validation=False`, catalog/assumption/batch/scenario IDs and exact seeds stored as text. Database writes enforce synthetic-only labels. The maintained [SQL examples](src/query_synthetic.sql) use the separate store; the empirical database is never opened for writing.

The combined ZIP has one top-level folder containing this study plus the original v1 study. It includes compressed snapshots, not the large uncompressed SQLite files. `query_store.py` verifies checksums, restores the appropriate synthetic snapshot if absent, then opens a read-only connection.

## Boundaries

All numeric parameters, virtual members and dependencies are hypothetical. This is not a DTCC production replica, an official margin/default-allocation formula, real-world probability estimate, historical causal test or machine-learning training result. No actual service/member mapping is inferred from generated fixtures. Different-service notional/cash/queue measures must not be ranked together.

The original data gaps remain.
