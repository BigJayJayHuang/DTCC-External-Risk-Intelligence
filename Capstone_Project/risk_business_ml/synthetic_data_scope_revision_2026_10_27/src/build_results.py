"""Explain the corrected source scope and missing-link-only results."""
from pathlib import Path
import json
import pandas as pd
from source_policy import ROOT

def main():
    receipt=json.loads((ROOT/'results/execution_receipt.json').read_text())
    f=pd.read_csv(ROOT/'data/gap_runs.csv',float_precision='round_trip',dtype={'scenario_seed':'string'})
    specs={r['scenario_id']:r for r in json.loads((ROOT/'results/scenario_definitions.json').read_text())}
    rows=[]
    for sid,g in f.groupby('scenario_id',sort=False):
        spec=specs[sid];x=g.primary_value
        rows.append({'scenario_id':sid,'model_id':spec['model_id'],'role':spec['role'],'primary_metric':g.primary_metric.iloc[0],
                     'primary_units':g.primary_units.iloc[0],'mean':x.mean(),'p05':x.quantile(.05),'p95':x.quantile(.95),'replications':len(g),
                     'observed_fields_regenerated':False,'source_type':'hybrid_scenario','empirical_validation':False})
    s=pd.DataFrame(rows);s.to_csv(ROOT/'results/scenario_summary.csv',index=False,float_format='%.17g')
    def stress(model):return float(s[s.model_id.eq(model)&s.role.eq('stress')]['mean'].iloc[0])
    auction=stress('auction_missing_cash');tba=stress('tba_missing_ladder')*100;concentration=stress('concentration_missing_members')
    tests=receipt['unit_tests']['tests_run']
    cn=f'''# Revision: real data is not generated; only missing steps are simulated

**The earlier expansion was too broad and has been corrected.** Real data first is a method for choosing data, not a label stuck on results at the end as“simulated”. Steps with real data still use the original empirical results; only variables/processes not yet obtained enter conditional simulation. Statistical insignificance, a failed test or a short sample is not“missing data”.

## 56 How the chains are routed

- **9 chains keep their real-data specifications**: including GSD Treasury volatility → margin, MBSD/NSCC market volatility → VM, NSCC margin and backtesting; some still need a calendar or design added and cannot switch to random business data.
- **22 chains have partial real data**: real fields, dates, units and results are kept, with assumptions only for the missing steps.
- **18 chains lack dedicated business data**: listed as candidates for conditional simulation, which does not mean all 18 have completed new tests.
- **7 chains first need facts/definitions**: for example watch lists, legal contingency decisions, specific dependencies or policy triggers; evidence that something“really happened”cannot be generated randomly.

[56-chain step-by-step list](SOURCE_PRIORITY_EN.md) states the existing real parts, the fields that must not be generated and the allowed simulation scope; the [CSV](results/source_priority_EN.csv) can be filtered directly.

## Three demonstrations run under the new rules

| Chain and demonstration | Real data held fixed | Missing parts simulated only | Checks in this round |
|---|---|---|---|
| GSD Auction funding path | Actual September 2026 issue dates, 37 records, total USD 2.658 trillion **offering amount** | Unknown actual allotment/clearing participation/netting conversion shares, available funds and delays | Funds and unpaid amounts conserved; original dates and offering amounts unchanged |
| MBSD TBA Maturity path | 2026Q2 broad unsettled guarantee notional of **USD 562 billion** | Undisclosed TBA share, maturities and extensions | Positions conserved; the broad total cannot be treated as the real TBA-specific amount |
| NSCC Member concentration path | 2026Q2 top-five member position quarterly average share **36.49%**; peak **40.25%** listed separately | Virtual member distribution consistent with the real average share and a hypothetical add-on function | Top-five total share, ranking and total conserved; no real member identities invented |

15 scenarios in total, each with 100 paired runs,**1,500 run groups and 62,500 scenario/trajectory records**;{tests}unit checks passed. The program rejects generation requests for known real fields and checks that the frozen source files were not changed.

Under current assumptions, the average outputs of the stress scenarios are: auction path peak unpaid amount**{auction:,.2f}USD million**; TBA path peak matured-but-unsettled / hypothetical initial TBA stock**{tba:.2f}%**; concentration path hypothetical add-on**{concentration:.4f}normalized units** (total exposure set to 100, **not dollars**). These only show model results when missing parameters take the current assumptions; they are not an actual GSD shortfall, a real TBA failure share or a real NSCC add-on amount. Full scenario values are in the [results table](results/scenario_summary.csv).

## What this kind of test can answer

The flow is: **keep existing real data → define reasonable assumptions and ranges only for missing variables → check funding/position/ranking constraints → compare baseline, stress, mitigation and unrelated-event controls → report assumption sensitivity**.

It can check“if the missing step looks like this, what would the consequences be”and whether the program is self-consistent; it cannot prove that a shock actually reached this business in real history. The simulated member distribution is not real member data; the NSCC quarterly average share is not a single-day or quarter-end position. The auction offering amount is also not actual allotment or GSD obligation. The original real tests, real database and team scoring were not replaced or modified.

The stricter distinction is: where there is a factual basis but the internal process is missing, conditional simulation is allowed; where even the fact, business dependency or legal trigger is unconfirmed, mark it unconfirmed first and never fill it with random labels as event evidence. Missing from the collected material also does not prove that public data can never be obtained.

Sources, fields and programs: [Frozen real inputs](inputs/observed_source_manifest.json) · [Field-level provenance](results/field_provenance.json) · [Specific assumptions](results/model_assumptions.json) · [Run receipt](results/execution_receipt.json). The earlier 131 broad hypothetical scenarios are kept as a historical program experiment and no longer define the current“gap-filling”coverage.
'''
    en=f'''# Corrected scope: preserve real data; simulate missing steps only

**The earlier expansion was too broad and has been corrected.** Source precedence must determine the inputs, not merely appear as a synthetic-data label afterward. Existing real-data tests remain authoritative, including weak or insignificant results. A failed threshold or short sample is not missing data.

## Source routes across56chains

- **9 use existing real-data specifications.** Some calendar/design work remains; do not generate replacement business observations.
- **22 preserve observed components and permit simulation only for missing steps.**
- **18 lack dedicated service data and are conditional-simulation candidates.** This is not a claim that18new tests are complete.
- **7 require facts/definitions first.** Actual legal decisions, Watch List actions, dependencies and triggers cannot be manufactured as evidence.

The[56-chain ledger](SOURCE_PRIORITY_EN.md) and[CSV](results/source_priority_EN.csv) identify observed components, forbidden replacements and permitted assumptions.

## Three corrected runnable examples

| Chain/example | Real data held fixed | Missing quantities assumed | Checks |
|---|---|---|---|
| GSD auction funding | Actual September2026issue dates and37records totalling USD2.658trillion **offered supply** | Unknown award/clearing participation/netting conversion and cash availability/delay | Cash and unpaid-obligation conservation; dates and offered amounts unchanged |
| MBSD TBA ladder | Actual2026Q2 broad unsettled-guarantee notional, **USD562billion** | Undisclosed TBA share, maturity ladder and deferral | Stock conservation; broad total is not actual TBA-only stock |
| NSCC member concentration | Actual2026Q2 top-five position-share quarterly average **36.49%**, with peak **40.25%** separate | Compatible virtual member allocation and hypothetical add-on rule | Aggregate, rank and normalization constraints; no real identities inferred |

There are15scenarios with100paired paths each: **1,500runs and62,500scenario/trace records**; {tests}unit checks passed. The source policy rejects generation requests for observed fields and verifies unchanged frozen files.

Under the current stress assumptions, means are **USD{auction:,.2f}million** peak unpaid auction obligations, **{tba:.2f}%** peak overdue / assumed initial TBA stock, and **{concentration:.4f}normalized exposure units** for the hypothetical concentration add-on (total100, **not dollars**). These are not observed GSD shortfalls, actual TBA failure rates or actual NSCC calls. See[all scenarios](results/scenario_summary.csv).

## What this tests

**Preserve real observations → assume only missing quantities/ranges → enforce resource/stock/rank constraints → compare baseline, stress, mitigation and unrelated controls → report sensitivity to assumptions.**

This answers what would happen under explicit missing-link assumptions and checks implementation coherence. It cannot establish that a real historical event reached a business. A virtual member distribution is not an observed book; quarterly-average concentration is not a daily or quarter-end portfolio. Offered supply is not awarded supply or a GSD obligation. Original empirical tests, the real database and teammate scores are unchanged.

Conditional simulation is appropriate when facts are supported but an internal process is missing. Unconfirmed incidents, dependencies or legal triggers remain unconfirmed, rather than being filled with random event labels. Missing from collected data is not proof that public data are permanently unavailable.

[Frozen sources](inputs/observed_source_manifest.json) · [Field-level provenance](results/field_provenance.json) · [Assumptions](results/model_assumptions.json) · [Execution receipt](results/execution_receipt.json). Earlier131broad hypothetical scenarios remain historical implementation experiments, not the current gap-only coverage count.
'''
    # Only fixed prose replacements; never modify identifiers or paths.
    for a,b in [('across56chains','across 56 chains'),('The[','The ['),('and[','and ['),('September2026issue','September 2026 issue'),('and37records','and 37 records'),('USD2.658trillion','USD 2.658 trillion'),('Actual2026Q2','Actual 2026Q2'),('USD562billion','USD 562 billion'),('are15scenarios','are 15 scenarios'),('with100paired','with 100 paired'),('1,500runs','1,500 runs'),('and62,500scenario','and 62,500 scenario'),('}unit','} unit'),('total100','total 100'),('See[','See ['),('Earlier131broad','Earlier 131 broad')]:en=en.replace(a,b)
    en=en.replace(f'{tests}unit',f'{tests} unit').replace(f'USD{auction:,.2f}million',f'USD {auction:,.2f} million').replace(f'{concentration:.4f}normalized',f'{concentration:.4f} normalized')
    (ROOT/'RESULTS_EN.md').write_text(en)
    print('Built corrected bilingual results for3missing-link examples.')

if __name__=='__main__':main()
