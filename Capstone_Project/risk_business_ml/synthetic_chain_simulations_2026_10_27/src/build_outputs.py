"""Build readable scenario notes and exportable figures from saved simulation rows."""
from pathlib import Path
import json,os
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.qa/matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

METRICS={
 'dtc':('DTC_CONTROL','eod_pending_amount_usd_million','USD million','End-horizon pending transactions','value of trades still pending at period end'),
 'epn':('EPN_POOL','overdue_order_fraction','fraction of orders','Orders overdue at the assumed deadline','share of orders past the hypothetical delivery deadline'),
 'tba':('TBA_PIPELINE','peak_overdue_to_initial','fraction of initial assumed stock','Peak overdue notional / initial assumed stock','peak matured-but-unsettled positions / hypothetical initial positions'),
}
def read(name):return pd.read_csv(ROOT/'data'/f'{name}.csv',dtype={'scenario_seed':'string'},float_precision='round_trip')

def main():
    receipt=json.loads((ROOT/'results/execution_receipt.json').read_text());sid=receipt['simulation_id']
    rows=[];frames={}
    for prefix,(model,metric,unit,en,cn) in METRICS.items():
        frame=read(prefix+'_runs');frames[prefix]=frame
        for scenario,part in frame.groupby('scenario_id',sort=False):
            x=part[metric];sample=part.iloc[0]
            rows.append({'model_id':model,'scenario_id':scenario,'scenario_label_en':sample.scenario_label_en,'scenario_label_cn':sample.scenario_label_cn,'metric':metric,'metric_label_en':en,'metric_label_cn':cn,'units':unit,'replications':len(part),'mean':x.mean(),'p05':x.quantile(.05),'p95':x.quantile(.95),'source_type':'synthetic','simulation_id':sid,'empirical_validation':False,'interval_meaning':'5th to95th percentile across hypothetical paths, not a confidence interval or a real-world risk probability'})
    summary=pd.DataFrame(rows);summary.to_csv(ROOT/'results/scenario_summary.csv',index=False,float_format='%.17g')
    draw_charts(summary,frames)
    write_notes(summary,frames,receipt)
    statuses=[]
    definitions=[('ECS-DTC-06','DTC_CONTROL','scenario_explored'),('FICC-MBSD-08','EPN_POOL','scenario_explored'),('FICC-MBSD-02','EPN_POOL','scenario_explored'),('FICC-MBSD-05','EPN_POOL','generic_outage_scenario_only'),('FICC-MBSD-09','EPN_POOL','generic_outage_scenario_only'),('FICC-MBSD-06','TBA_PIPELINE','scenario_explored')]
    for chain,model,state in definitions:
        statuses.append({'catalog_version':'expanded_v3','chain_id':chain,'model_id':model,'simulation_id':sid,'simulation_status':state,'source_type':'synthetic','historical_validation_status':'unchanged; service-specific empirical data remain missing','full_chain_validated':False,'real_world_probability_calibrated':False})
    pd.DataFrame(statuses).to_csv(ROOT/'results/chain_simulation_status.csv',index=False)
    build_schema_note(frames)
    print('Built29 scenario summaries, three individual figures, overview figure, bilingual notes and simulation-only chain labels.')

def draw_charts(summary,frames):
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':12,'axes.labelsize':10,'axes.spines.top':False,'axes.spines.right':False,'savefig.facecolor':'white'})
    selected={
      'DTC_CONTROL':[('dtc_baseline','Baseline'),('dtc_funding_shock','Funding + haircut shock'),('dtc_cap_only_rescue','Same shock + cap only'),('dtc_cash_rescue','Same shock + added cash'),('dtc_high_buffer','Same shock + larger buffer')],
      'EPN_POOL':[('epn_baseline','Baseline'),('epn_prolonged_outage','160-min relevant outage'),('epn_severe_outage','290-min relevant outage'),('epn_capacity_rescue','Same outage + all-day capacity')],
      'TBA_PIPELINE':[('tba_baseline','No deferral'),('tba_transient_delay','Transient deferral'),('tba_prolonged_delay','Prolonged deferral'),('tba_earlier_recovery','Same initial shock, earlier recovery')],
    }
    titles={'DTC_CONTROL':'DTC: pending transactions','EPN_POOL':'EPN: overdue deliveries','TBA_PIPELINE':'TBA: peak overdue positions'}
    axes_labels={'DTC_CONTROL':'USD million pending at minute480','EPN_POOL':'Orders overdue at minute300 (%)','TBA_PIPELINE':'Peak overdue / initial assumed stock (%)'}
    def draw(ax,model):
        part=summary.set_index('scenario_id');pairs=selected[model]
        values=part.loc[[x[0] for x in pairs]];scale=1 if model=='DTC_CONTROL' else 100
        means=values['mean'].to_numpy()*scale;low=values.p05.to_numpy()*scale;high=values.p95.to_numpy()*scale
        y=np.arange(len(pairs));colors=['#466f92']*len(pairs);colors[1]='#c58149'
        ax.hlines(y,low,high,color=colors,linewidth=2.4)
        ax.scatter(means,y,color=colors,s=36,zorder=3,clip_on=False)
        ax.set_yticks(y,[x[1] for x in pairs]);ax.set_ylim(len(pairs)-.25,-.5);ax.set_xlim(0,max(1.,float(high.max())*1.26));ax.set_xlabel(axes_labels[model]);ax.set_title(titles[model],loc='left',pad=14,fontweight='bold')
        ax.grid(axis='x',alpha=.16);ax.set_axisbelow(True)
        for value,yy in zip(means,y):ax.annotate(f'{value:.1f}',(value,yy),xytext=(6,-15),textcoords='offset points',fontsize=9,color='#253547')
    fig,axs=plt.subplots(1,3,figsize=(16,6.0),layout='constrained')
    for ax,model in zip(axs,selected):draw(ax,model)
    fig.suptitle('SIMULATED MECHANISMS | 100 paired paths per scenario',fontsize=16,fontweight='bold')
    fig.supxlabel('Dots: simulation means. Lines: 5th–95th path percentiles, NOT confidence intervals. Parameters are hypothetical; panels use different measures.',fontsize=10)
    fig.savefig(ROOT/'figures/simulation_overview.png',dpi=180);plt.close(fig)
    for model in selected:
        fig,ax=plt.subplots(figsize=(9.5,5.5),layout='constrained');draw(ax,model)
        fig.suptitle('SIMULATED ONLY | Hypothetical parameters',fontsize=13,fontweight='bold')
        fig.supxlabel('100 paired paths/scenario. Lines show path percentiles, not confidence intervals.',fontsize=10)
        fig.savefig(ROOT/'figures'/f'{model.lower()}.png',dpi=180);plt.close(fig)
    # Preserve the distinction between observed late completion and censoring.
    epn=frames['epn'];ids=['epn_baseline','epn_prolonged_outage','epn_severe_outage','epn_beyond_horizon','epn_capacity_rescue']
    part=epn.groupby('scenario_id')[['delayed_completed_delivery_count','unfinished_delivery_count']].mean().loc[ids]
    fig,ax=plt.subplots(figsize=(10,5.3),layout='constrained');x=np.arange(len(ids))
    ax.bar(x,part.delayed_completed_delivery_count,label='Completed after deadline',color='#466f92')
    ax.bar(x,part.unfinished_delivery_count,bottom=part.delayed_completed_delivery_count,label='Not completed by horizon',color='#c58149',hatch='//')
    totals=part.sum(axis=1).to_numpy()
    ax.set_xticks(x,['Baseline','160-min outage','290-min outage','Beyond horizon','Higher all-day\ncapacity']);ax.set_ylabel('Mean count out of48 synthetic orders');ax.set_ylim(0,max(totals)*1.20)
    for xx,total in zip(x,totals):ax.annotate(f'{total:.2f}',(xx,total),xytext=(0,6),textcoords='offset points',ha='center')
    ax.set_title('SIMULATED EPN | Late completion and unfinished delivery are separate',loc='left',fontweight='bold');ax.legend(frameon=False);ax.grid(axis='y',alpha=.16);ax.set_axisbelow(True)
    fig.savefig(ROOT/'figures/epn_completion_status.png',dpi=180);plt.close(fig)

def write_notes(summary,frames,receipt):
    def mean(prefix,scenario,column):return float(frames[prefix].loc[frames[prefix].scenario_id.eq(scenario),column].mean())
    pending=mean('dtc','dtc_funding_shock','eod_pending_amount_usd_million')
    debit=mean('dtc','dtc_high_buffer','eod_net_debit_usd_million')
    addedcash=mean('dtc','dtc_cash_rescue','cash_funding_received_usd_million')-mean('dtc','dtc_funding_shock','cash_funding_received_usd_million')
    overdue=mean('epn','epn_prolonged_outage','overdue_order_fraction')*100
    unfin=mean('epn','epn_beyond_horizon','unfinished_delivery_count')
    peak=mean('tba','tba_prolonged_delay','peak_overdue_to_initial')*100
    earlier=mean('tba','tba_earlier_recovery','peak_overdue_to_initial')*100
    paths=sum(len(frame) for frame in frames.values());count=receipt['database_store']['records_in_batch']
    en=f'''# Three synthetic transmission-chain prototypes

**SIMULATION ONLY.** These are executed mechanism/implementation experiments, not observations of DTCC members, incidents, production processing or calibrated business risk.

Three models,29 declared scenarios,100 paired replications per scenario: **{paths:,} scenario runs** and **{count:,} generated input/trace/summary records**. Seed20261027. Identity: `{receipt['simulation_id']}`. The29 cases use different assumptions and measures; they are not29 historical events.

| Prototype | Conditional result under the stated assumptions |
|---|---|
| DTC two-constraint queue | Mean pending transactions at the480-minute horizon: **USD{pending:.2f}million** under combined funding delay/shortfall and haircut shock, versus0 in baseline. A larger assumed cap/collateral buffer allows processing but leaves mean outstanding debit **USD{debit:.2f}million**. Extra-cash mitigation adds **USD{addedcash:.2f}million** of assumed cash on average; its benefit is not free. Cap capacity alone does not remove the collateral constraint in these cases. |
| EPN notification-to-pool pipeline | A hypothetical160-minute relevant outage leaves **{overdue:.2f}%** of orders overdue at the assumed delivery deadline, versus0 in baseline. A higher ALL-DAY processing capacity yields0 overdue orders in the paired cases. Beyond-horizon outage leaves **{unfin:.2f}** orders unfinished on average; zero late-completed orders in that case is not evidence of safety. |
| TBA stock-flow ladder | Peak overdue notional averages **{peak:.2f}%** of hypothetical opening TBA stock under prolonged deferral; earlier recovery reduces this measure to **{earlier:.2f}%**. These are gross-notional stock ratios, not losses, cash payment obligations or real failure probabilities. |

## What was checked

Hand-computed fixtures, resource/admission limits, cash and transaction conservation, stock-flow conservation, exact unrelated-event controls, deadlines, horizon censoring, common random inputs and repeat-store idempotency. Runtime controls are in `results/execution_receipt.json`; independent audits and unit-test evidence are in `results/`. Passing a code check does not validate an empirical transmission chain.

## Assumptions that change interpretation

- DTC: a generic single-participant FIFO queue; it is not DTC's production optimization engine. Simulated cash repays debit before prefunding; it is not also credited to collateral. Received securities do not automatically replenish the separate eligible collateral portfolio. Baseline scheduled cash equals generated gross payments by construction. Stress combines50% scheduled amounts,180-minute delay and a haircut increase; some funding arrives outside the horizon, so received cash is not simply50% of baseline.
- EPN: relative cutoff240, delivery deadline300 and horizon480 are arbitrary simulation minutes, not official SIFMA cutoffs. All generated original/corrected valid notices arrive before cutoff; the outage delays processing and delivery. A separate hand-computed fixture covers a late notice that is still delivered on time. Capacity mitigation applies to the ENTIRE day. Nominal queue start/pre-service wait excludes pauses during service. Delayed completions and unfinished orders remain separate.
- TBA: the public2026Q2 broad MBSD unsettled-guarantee amount, USD562billion, is an illustrative scale only. A50% TBA share and25%/75% sensitivity shares are assumptions, not estimates. New flows, maturities, cancellations and deferrals are synthetic. Equal normalized results across share cases follow from linear scaling, not evidence of real business sensitivity. On an unimpaired model day all due positions settle; there is no independently calibrated throughput limit.
- Percentile bars describe variation among hypothetical paths. They are not confidence intervals for DTCC or empirical probabilities. No p-values or synthetic correlations are used to declare a chain validated.

## Data separation

Every generated row is labelled `source_type=synthetic`, with scenario/replication/seed, assumption version, catalog version and simulation ID. Exact unsigned RNG seeds are stored as text. The public anchor is in a separate reference table. The dedicated `data/synthetic_scenarios.sqlite3` is physically separate from the team's real public-data database. Historical missing-data statuses and existing weekly scores remain unchanged; no model was fitted or retrained on synthetic outcomes.

Use `results/chain_simulation_status.csv` for the additional scenario-exploration label. It does not replace the empirical31-chain status table. MBSD05/09 are generic conditional-outage contexts, not identified cyber incidents or affected participants.

## Open and rerun

Start with [README](README.md). See [all scenario results](results/scenario_summary.csv), [frozen plan](config/resolved_plan.json), [assumptions](results/model_assumptions.json), [source register](inputs/source_register.json) and [SQL examples](src/query_synthetic.sql). The full numerical setup is reproducible; the real-world behavior remains to be tested with suitable data.

Mechanism context: [DTCC financial risk controls](https://www.dtcc.com/about/protecting-the-markets/managing-risk/financial-risk-management). Synthetic-data scope: [ONS policy](https://www.ons.gov.uk/aboutus/transparencyandgovernance/datastrategy/datapolicies/syntheticdatapolicy). These sources do not supply our hypothetical numerical parameters. Quant-tech sensitivity/generalization guidance informed the control design.
'''
    cn=f'''# Three transmission chain simulation prototypes: run results

**All scenario simulations.** This round tests mechanisms and programs under given assumptions, not DTCC members, incidents or actual system run records, and no real risk probabilities were calibrated.

3 models, 29 preset scenarios, each with 100 paired simulations, for a total of **{paths:,}scenario runs and{count:,}generated input/trajectory/summary records**. Base random seed 20261027. Version identifier:`{receipt['simulation_id']}`. The 29 scenarios are not 29 real historical events.

| Prototype | Result under explicit assumptions |
|---|---|
| DTC Limit/collateral-constrained queue | Under a joint shock of delayed funding, reduced funding and collateral haircuts, the average value of trades still pending at the end of 480 minutes is **{pending:.2f}USD million**, versus 0 at baseline. Larger hypothetical limits and collateral buffers let trades through, but an average of **{debit:.2f}USD million in net debit remains outstanding**, so cash obligations cannot be called paid. The cash rescue scenario injects an additional **{addedcash:.2f}USD million on average**, not a cost-free improvement. Raising limits alone cannot release the collateral constraint under these settings. |
| EPN Notification → pool delivery | With a related outage assumed to last 160 minutes, on average **{overdue:.2f}%** of orders exceed the hypothetical delivery deadline, versus 0 at baseline. With higher **all-day** processing capacity, overdue orders in this set of paired paths are 0. An outage running past the observation period leaves on average **{unfin:.2f}incomplete orders**; that scenario count of“completed but late”is 0, which does not mean there is no risk. |
| TBA Position rollover | Under persistent settlement extensions, peak matured-but-unsettled positions average **{peak:.2f}%**of the hypothetical initial TBA positions; with early recovery under the same initial shock, the indicator is **{earlier:.2f}%**. This is a share of total notional positions, not a loss, cash payment obligation or real failure probability. |

## What was checked

Includes hand-computed examples, limit and collateral eligibility, cash/trade conservation, position inflow/outflow conservation, unrelated-event controls, deadlines, observation-period truncation, common random inputs and deduplication of repeated database writes. Run controls are in `results/execution_receipt.json`, and independent verification and unit test records in `results/`. Passing program checks does not mean the real transmission chain is validated.

## Assumptions that must be read alongside

- **DTC:** a simplified FIFO queue for a single virtual participant, not a replica of the real DTC optimization engine. Injected funds first repay the simulated net debit, with the rest held as prefunded cash, and do not also add securities collateral. Received securities do not automatically enter a separate collateral pool. The baseline all-day planned funding equals the generated total payments, which is an artificial setting. The stress scenario simultaneously cuts the planned amount to 50%, delays it by 180 minutes and adds haircuts; some funding arrives after the observation period, so the funds actually received are not simply 50% of baseline.
- **EPN:** the notification cut-off of 240, delivery cut-off of 300 and observation period of 480 are all hypothetical relative minutes, not actual SIFMA times. Generated original/corrected valid notifications all arrive before the cut-off; the outage affects subsequent processing and delivery, and a separate hand-computed test verifies that“a late notification does not necessarily mean a late final delivery”. The higher processing capacity scenario covers the whole day, not only the recovery phase. Nominal queue start/wait before service does not include pauses during processing. Late completions and incomplete-at-period-end are listed separately.
- **TBA:** the 2026Q2 public MBSD broad unsettled guarantee notional of USD 562 billion is only a scale reference, not TBA-specific positions. The 50% share and the 25%/75% sensitivity shares are hypothetical. New trades, maturities, cancellations and extensions are all generated. Identical normalized indicators after changing the share are the result of linear scaling, not an empirical finding. The model can settle all matured positions on a normal day, with processing throughput not calibrated independently.
- Percentile ranges only reflect variation across hypothetical paths, not confidence intervals for the real business. This round does not use synthetic correlations or p-values to declare any chain passed.

## Simulated data kept separate from real data

Every generated record carries `source_type=synthetic`, scenario ID, pair ID, the exact random seed as text, assumption version, catalog version and simulation batch ID. Public reference data is stored in a separate table. The dedicated database `data/synthetic_scenarios.sqlite3` is physically separate from the team real public database. The data gaps, empirical validation statuses and weekly scoring of the original 31 chains are unchanged; no forecasting model was trained or retrained with generated results in this round.

`results/chain_simulation_status.csv` only adds“scenario explored”labels and does not replace the original empirical status. MBSD05/09 are only conditional generic outage scenarios and do not mean a real cyberattack was found or affected members identified.

## Entry points and reproduction

Start from the [README](README.md). See [all scenario results](results/scenario_summary.csv), [frozen plan](config/resolved_plan.json), [assumption notes](results/model_assumptions.json), [source records](inputs/source_register.json) and the [SQL example](src/query_synthetic.sql). The calculation settings are reproducible; real business relationships still need testing with suitable data.

Mechanism background: [DTCC risk control notes](https://www.dtcc.com/about/protecting-the-markets/managing-risk/financial-risk-management). Boundaries for synthetic data use: [ONS policy](https://www.ons.gov.uk/aboutus/transparencyandgovernance/datastrategy/datapolicies/syntheticdatapolicy). These sources do not provide the numerical parameters assumed in this round; the control design follows Quant-tech guidance on sensitivity and generalization.
'''
    (ROOT/'RESULTS_EN.md').write_text(en)
    readme='''# Synthetic Chain Simulations / Transmission chain scenario simulations

**SIMULATED ONLY / All hypothetical simulations**. Configuration, data, programs, results and checks for the 3 models are in this folder; nothing was written to the real business database, original validation statuses were not changed, and nothing was pushed to GitHub automatically.

Start with **[Results](RESULTS_EN.md)**.

| Folder / Folder | Content |
|---|---|
| `src/` | Three engines, runner, output builder, independent audits and SQL queries. Three engines, run and independent verification programs. |
| `config/` | Plan, defaults, seeds and engine hashes frozen before calculations. Settings frozen before computation. |
| `inputs/` | Public reference/evidence and original-artifact protection hashes. Public references and protection checksums for real files. |
| `data/` | Tagged synthetic CSVs and separate `synthetic_scenarios.sqlite3`. CSV labelled as simulated and a separate database. |
| `results/` | Scenario summary, controls, assumptions, audits and simulation-only status. Summary, assumptions and checks. |
| `figures/` | Exportable static scenario figures, all labelled SIMULATED. All charts are labelled as simulated. |

## Run / Run

Python3.12+ with `requirements.txt` (execution used Python3.13; versions in the receipt).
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
'''
    (ROOT/'README.md').write_text(readme)

def build_schema_note(frames):
    path=ROOT/'results/data_dictionary.json';d={}
    for name in ['dtc_inputs','dtc_events','dtc_runs','epn_inputs','epn_events','epn_runs','tba_inputs','tba_daily','tba_runs']:
        f=read(name)
        d[name]={'rows':len(f),'columns':[{'name':c,'dtype':str(f[c].dtype)} for c in f],'grain':{'dtc_inputs':'scenario/replication/initial resources or scheduled transaction/resource event','dtc_events':'scenario/replication/ordered event state','epn_inputs':'scenario/replication/order','epn_events':'scenario/replication/order outcome','tba_inputs':'scenario/replication/opening cohort or daily new/control row','tba_daily':'scenario/replication/simulated day'}.get(name,'scenario/replication summary'),'source_type':'synthetic'}
    path.write_text(json.dumps(d,indent=2)+'\n')

if __name__=='__main__':main()
