# Complete transmission chain catalog (v3)

October 21, 2026. This release covers all 45 reference chains in the DTCC-supplied document and keeps 11 team extensions, for 56 routes in total. All 25 v2 routes and all 22 legacy mappings are preserved; 31 reference chains are added.

| Business line | Total | Added in this round |
|---|---:|---:|
| FICC | 23 | 13 |
| ECS | 26 | 11 |
| Asset Services | 4 | 4 |
| WIS | 3 | 3 |
| Total | 56 | 31 |

## Files

- `Transmission_Chains_v3_EN.docx`: complete catalog with existing chains, new chains, old-to-new ID mapping and test carry-over notes.
- `chain_registry_v3.json`: all 56 structured routes, reference-catalog coverage, status of the 31 additions, the 22 legacy mappings, the old test snapshot and optional monitoring indicators.
- `New_Reference_Chains_v3_EN.md`: only the 31 chains added in this round, with their optional monitoring indicators.

## Notes

Every new chain is untested, and its data readiness has not been assessed mechanism by mechanism. Monitoring indicators suggested by the reference file do not mean the data has been collected or validated. No collection, training, testing or scoring was done in this round. Historical evidence remains the October 16, 2026 snapshot; v2 files and historical results are unchanged.

Join results on both the definition version and the chain ID. Reused reference IDs can describe mechanisms different from legacy v1 IDs and must not inherit old results. Asset Services and WIS keep the business classification given in the reference file.
