# Real data first; simulate missing steps only

**This revision replaces the earlier broad simulation scope.** Fields with real data use the observed values directly; assumptions are allowed only for steps that cannot be obtained from the collected material. A weak, insignificant or small-sample real test is never a reason to switch to generated data.

- [56-chain source priority](SOURCE_PRIORITY_EN.md)
- [Results](RESULTS_EN.md)
- [Per-chain CSV](results/source_priority_EN.csv)

| Current handling | Chains | Meaning |
|---|---:|---|
| Keep real data | 9 | Use existing real-data specifications; some calendar/design work remains. |
| Real data plus missing steps | 22 | Keep observed inputs and results; conditional simulation only for missing fields or mechanisms. |
| Lacking dedicated data | 18 | Candidates for conditional scenarios; this does not mean 18 new tests are complete. |
| Resolve facts/definitions first | 7 | Actual legal decisions, dependencies, memberships or triggers are never generated. |

These are data-handling routes, not "chain validated" ratings.

## What changed

The broad GSD/MBSD/NSCC market engines are retired from the active gap-testing scope, because actual market signals, margin and VM outcomes already exist. Earlier toy results for concentration, cross-margining, SLD, auctions and TBA must not replace their observed aggregates; real and missing data are separated field by field, and whole chains are never regenerated at random. The earlier folders keep their historical results and carry a superseded-scope notice.

The corrected runnable examples bind actual source values first, then vary only the missing quantities:

1. Actual Treasury issue dates and offered supply → assumed unobserved clearing/obligation share and cash → conditional funding gap.
2. Actual broad MBSD unsettled notional → assumed TBA share, maturity ladder and deferrals → conditional overdue stock.
3. Actual NSCC concentration aggregate → feasible unobserved member distributions → hypothetical add-on in normalized exposure units.

They do not generate new real events, real member lists or official risk-control formulas.

## Reproduce

```bash
python3 -m unittest discover -s tests -v
python3 src/build_scope.py
python3 src/run_gap_only.py
python3 src/audit_gap_sources.py
```

`inputs/observed/` contains immutable real-source snapshots, and `source_policy.py` rejects any request to generate an observed field. Model outputs are kept separate from the empirical database and the original tests. Earlier ZIP packages are frozen historical snapshots; the current scope is defined by this folder.

[Independent source and arithmetic audit](results/independent_source_audit.json) · [Final checks](results/verification.json)
