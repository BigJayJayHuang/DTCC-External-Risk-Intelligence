> **Scope corrected (2026-10-27):** This is an earlier, broad hypothetical batch, not the current missing-data-only study. Observed fields must never be replaced by generated values. Use the [real-data-first revision](../synthetic_data_scope_revision_2026_10_27/README.md) and its 56-chain step-level ledger instead; the original numbers are kept only as historical implementation experiments.

# Synthetic chain simulations

**SIMULATED ONLY.** Configuration, data, programs, results and checks for the 3 models are in this folder. Nothing was written to the real business database, original validation statuses were not changed, and nothing was pushed to GitHub automatically.

Start with **[Results](RESULTS_EN.md)**.

| Folder | Contents |
|---|---|
| `src/` | Three engines, runner, output builder, independent audits and SQL queries. |
| `config/` | Plan, defaults, seeds and engine hashes frozen before calculation. |
| `inputs/` | Public reference evidence and original-artifact protection hashes. |
| `data/` | Tagged synthetic CSVs and a separate `synthetic_scenarios.sqlite3`. |
| `results/` | Scenario summary, controls, assumptions, audits and simulation-only status. |
| `figures/` | Static scenario figures, all labelled SIMULATED. |

## Run

Python 3.12+ with `requirements.txt` (execution used Python 3.13; versions in the receipt).
From this folder:

```bash
python3 -m unittest discover -s tests -v
python3 src/run_simulations.py --seed 20261027 --replications 100
python3 src/build_outputs.py
python3 src/audit_epn_tba.py
python3 src/verify_outputs.py
python3 src/query_store.py
```

The source-generated plan and simulation ID change if engine code or parameters change.
The same batch inserts no duplicate records. Exact unsigned scenario seeds are text in SQLite;
convert with `int(seed_string)` only when initializing an RNG. Inspect the views with a read-only
SQLite connection; example queries are in `src/query_synthetic.sql`. The ZIP ships the compressed
synthetic snapshot; `python3 src/query_store.py` verifies its checksums, restores it if needed,
and then queries it read-only. It never opens the team's real public-data database.

This is a simplified mechanism study, not a production replica, causal validation, real-world
loss/probability model, or a comparison ranking DTCC business lines. No synthetic row is a new
historical event or quarter. The ordinary project database and weekly scoring pipeline do not
read this dedicated store. A real-data anchor constrains scale, not unidentified portfolio shares.
