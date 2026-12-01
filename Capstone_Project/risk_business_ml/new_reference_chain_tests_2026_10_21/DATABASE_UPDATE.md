# Database update

2026-10-21. This import added **12,714 records**, increasing the project database from 42,722 to **55,436 records**.

| Dataset | Records added | Scope and limits |
|---|---:|---|
| `ofr_repo_observations` | 8,217 | Four final-vintage OFR repo series through 2026-06-30, including genuinely missing observations. |
| `treasury_auctions` | 3,594 | Completed auctions from 2018 to 2026-10-20 meeting the date and completion filters; the offering amount is announced supply, not actual awards. |
| `fund_flow_quarterly` | 212 | Two quarterly transaction series of 106 periods each (2000Q1–2026Q2), September 11, 2026 release vintage. |
| `chain_pqd_observations` | 68 | 66 additional PQD field records plus 2 2024Q4 rows that carry only financial-statement guarantee data; original and reconciled values are kept in separate columns. |
| `chain_pqd_cell_evidence` | 531 | Original cells, definitions, units, source files and hashes. |
| `financial_guarantee_reconciliation` | 46 | 23 quarters of GSD and MBSD financial-statement guarantee notes reconciled with PQD units. |
| `mbsd_activity_reconciliation` | 22 | MBSD activity reconciliation, including a sensitivity run that excludes two unit-corrected observations. |
| `public_source_documents` | 24 | Metadata for downloaded official responses; a rule description is not treated as an observed incident. |

## Storage

- Local database: `../../capstone_database/data/capstone.sqlite3`
- Shareable snapshot: `../../capstone_database/data/capstone.sqlite3.gz`
- Checksums and record counts: `../../capstone_database/data/snapshot_manifest.json`
- Import receipt: `results/database_import_receipt.json`
- Repeat-import check: `results/database_repeat_import_check.json`
- Example SQL: `../../capstone_database/research_queries.sql`

Shared sources are stored once and linked to the relevant business lines. Raw responses are deduplicated by SHA-256, with retrieval times, native units, missing values and failed requests preserved. A second import marked all 12,714 records as unchanged and added no records, versions or fetch logs. Existing PQD values and historical tests were not overwritten.

## Refresh scope

This is a reviewed batch import. The existing daily updater continues to refresh the sources it already has enabled; the source adapters added here are not yet enabled for automatic daily collection, and automatic refresh is explicitly disabled in their configuration. The local database and snapshot were updated; the GitHub release package was not updated for this import.

Raw responses are kept in the local evidence table; the shared snapshot contains structured data and evidence hashes, not the full response bodies. Undisclosed member, account or service-specific outcomes remain gaps. Association tests are exploratory evidence, not causal findings or calibrated risk scores.
