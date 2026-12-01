"""Parallel Chinese/English workflow explanation; shared facts are frozen separately."""

CN = [
{'title':'Project goal and delivery boundary', 'paras':[
'We are building a risk intelligence process that explains how external events affect different DTCC business lines. Inputs include public news, market time series and business disclosures; the output should be a set of evidence-backed“event × business line”impact cards that explain which path an impact might take, what to monitor and which key facts are still unknown.',
'A single news item should not become one shared risk score for every business line. We first confirm the event, then verify its link to specific business lines, assets, members or service providers, and then separate the external shock, business exposure, internal vulnerability and actual business response. Existing models and statistical tests constrain these judgments; they cannot replace business mechanisms and event evidence.',
'This report was prepared on October 15, 2026. The models and PQD tests still use frozen data through 2026Q2; public collection and the shared database were updated on October 14 and their cloud run was verified. The report date does not mean all data is observed through October 15, nor that the models were retrained today.'],
'table':(['Step','Work completed so far','Still to be completed'],[
['Public data','Collection prototype, shared database, source records, ten-business-line source mapping and daily GitHub workflow','Dynamic disclosure catalogs and some web pages still need manual review'],
['Business logic','FICC Nine transmission chains and the data needs and scope for the ten business lines','Event-level real exposure, processing volume and service quality evidence'],
['Training and testing','Ridge baseline models, risk category expansion, event tests, PQD associations and supplemental tests','Stable performance and causal identification on data from new periods'],
['Impact assessment','Explainable monitoring framework and candidate indicators','Reliable unified cross-business scoring and automated event attribution']]),
'note':'Reading order: the overall process first, then how data and models support judgments, and finally cross-business comparison and the event example.'},

{'title':'End-to-end workflow diagram','figure':True,'note':'Blue marks existing data or research steps; grey dashed lines mark business assessment modules still to be integrated or validated. Historical tests have been run, which does not mean the indicators, transmission paths or risk scores are validated.'},

{'title':'What data we start from and how it is processed','paras':[
'We split information into four types and keep each observation frequency. News says what happened; market data says how the external environment changed; business data says how the business responded; risk-buffer data describes how much the business could absorb before the shock. The four types cannot substitute for each other.[P1–P4]'],
'table':(['Data layer','Inputs used or collected','Use after processing'],[
['Public information','Federal Reserve, SEC, CFTC, ECB, BIS; DTCC notices; ESMA, FCA, Federal Register and others','Keep title, summary, source and time; form events for review and candidate business labels'],
['External markets','FRED SOFR, EFFR, Treasury yields, VIX, credit spreads and more; plus industry and public technology incident material','Build funding, rate, credit, equity and other channel features by economic meaning'],
['Business response','PQD, financial disclosures, FICC daily/monthly activity, ECS/ITP monthly snapshots, underwriting and RDS reports','Build outcome series by legal entity, service, period and unit'],
['Internal state','Margin, payment obligations, liquid resources and member concentration that were disclosed and available at the time','Build business-specific vulnerability candidates; undisclosed items stay missing']]),
'subsections':[
('Cleaning and storage rules',[
'Each public source is collected once and serves several business lines through a link table. Article deduplication and event merging are separate: the same URL usually means the same document; different reports are merged into one event ID only when entity, time and event facts agree, never automatically on keywords alone.',
'Publication time, event time, effective time, observation period, first collection and later versions are stored separately. A UTC timestamp is not invented when only a date is known. Missing values are not filled with zero, and quarterly values are not carried forward into daily business labels.',
'Monetary units are standardized and single-quarter and cumulative financial values are distinguished; the calendar-quarter index is completed before computing quarter-on-quarter changes. Raw values, field definitions, cells or page numbers, download links and hashes are kept. Historical revisions create new versions and never overwrite evidence.']),
('Time availability',[
'Daily features can only use information published before that day. Quarterly results can be used for after-the-fact research, but the largest shock in a quarter is only known after the quarter ends and cannot enter a real-time forecast for a day within the quarter.'])]},

{'title':'How transmission chains and paths are put into practice','paras':[
'A transmission chain answers“why it might be related”; a transmission path answers“which specific entities and business steps the shock passes through and which outcome it finally changes”. A complete chain is written as: event → risk channel → affected member or asset → specific service process → observable outcome, with supporting evidence and gaps noted next to each arrow. Logic comes before variable selection and training; a causal story must not be added after seeing a correlation.',
'Example: repo funding stress → relevant members find funding harder → pressure to pay margin or settlement amounts rises → if payment delays or defaults occur, GSD may need more contingency liquidity. Market spreads can only support the first step; member relationships, payment capacity and actual contingency needs must each be verified.[S1, P1]'],
'table':(['FICC Original nine chains','Business line and intermediate transmission steps','Business outcome to verify'],[
['1 Treasury market volatility','GSD: revaluation → position and default close-out risk → margin adjustment','Margin requirements, calls and stress exposure; not to be called losses directly'],
['2 Repo funding stress','GSD: member funding → margin and settlement payments','Payment obligations, funding sources and coverage'],
['3 Institutional financial deterioration','GSD/MBSD: first verify the member or clearing relationship → ability to perform','Real exposure, payment failures and default-management evidence'],
['4 Agency MBS changes','MBSD: price, duration, convexity and prepayment → MBS exposure','MBS Dedicated price signal and margin response'],
['5 Regulatory rule changes','GSD and others: scope and effective date → clearing access and process adjustment','Volume, implementation burden and compliance readiness'],
['6 Business and membership growth','GSD/MBSD: clearing scale and concentration → resource and capacity needs','volume, concentration, processing quality and resource changes'],
['7 Critical service outages','GSD/MBSD: verify dependencies → trade processing or settlement blocked','Availability, latency, backlog and recovery time'],
['8 MBS Data or notification problems','MBSD: data/pool notification → matching and delivery steps','Corrections, unmatched items, notification timeliness and settlement fails'],
['9 Clearing service competition','GSD: client adoption and alternatives → share, price and scale','Actual client migration, share and revenue evidence']]),
'note':'The nine chains are a list of mechanisms, not nine successfully trained models. Business growth, rule changes or competition news do not inherently mean losses.'},

{'title':'How the historical models were trained','paras':[
'The first stage trained association models for business indicators, not a news text classifier. We trained Ridge regressions (linear regression with a shrinkage penalty) separately by entity and target to reduce instability from small samples and correlated features. They show whether error improves after adding risk proxies, but cannot prove that a news item caused a business loss.[P2, S3]',
'The baseline model uses the prior-quarter change in the business indicator and quarterly seasonal terms; the enhanced model adds six risk proxies on the same base: volatility change, rate repricing, credit-conditions change, funding spread, regulatory announcement activity and monetary-policy announcement activity. Announcement counts only measure information activity, not risk severity.',
'There are 13 entity-target series: revenue growth and margin change for FICC, NSCC and DTC, and cleared trade sides and notional growth for GSD and MBSD. NSCC and DTC are legal-entity figures and cannot be combined into a fictional ECS segment revenue.'],
'table':(['Training step','What was done','Purpose'],[
['Define labels','Quarter-on-quarter growth or percentage-point change of real business indicators; missing targets are not fabricated','Make the model answer a clear, observable question'],
['Split by time','Training through 2025Q2; 2025Q3–2026Q2 held out for the original model','Avoid randomly shuffling a time series'],
['Choose parameters','Four sequential validation windows within the training period; alpha candidates 1, 10,100','Tuning never looks at the final hold-out error'],
['Training preprocessing','Standardization and necessary imputation of lagged controls are fitted only within each training fold','Prevent leakage of future information'],
['Same-sample comparison','The enhanced model is compared with the baseline on the same target and period MAE','Judge whether the added risk features provide incremental information']]),
'paras_after':[
'13 of the targets, 5 reduced mean absolute error (MAE) in the original hold-out period, but each target has only 2–4 usable test quarters. The experiment uses the currently downloaded historical vintage and same-quarter risk features, so it is an after-the-fact conditional association experiment and cannot be called a strict real-time forecasting backtest. Later material has already been viewed, so it can no longer serve as a new blind test set.',
'Training an event-level impact model in the next stage needs human-reviewed event-to-business labels, exposure and vulnerability as available at the time, clear outcome windows and more high-frequency business outcomes. A news impact classifier or loss forecasting model covering the ten business lines has not yet been trained and validated.']},

{'title':'How far indicator validation has gone','paras':[
'We use two kinds of tests: event tests check whether candidate indicators flag known stress windows; business association tests check whether indicators move together with the relevant business outcomes. They answer different questions, and“a market indicator lighting up”cannot stand in for“the business actually being hurt”.[P3–P5]'],
'table':(['Research stage','Results checked','How to interpret'],[
['12 risk category expansion','20 risk features, 482 same-quarter or lagged associations; 0 passed exploratory FDR 5%','Broader data coverage; no stable statistical relationship established yet'],
['Daily event tests','7 candidates, 4 passed the original event screen','The candidate reacts to the specified window; this is not validation of business impact'],
['Original next-quarter PQD tests','GSD, MBSD: no candidate passed both thresholds; two NSCC funding candidates passed only the first screen','NSCC Intervals cross zero and the BH correction fails; transmission cannot be confirmed'],
['Supplemental business-response tests','882 records in total; 48 passed plain BH 5% in the full sample, and in the earlier sample 0','Post-hoc extension, unstable across periods; plain p-values do not fully handle serial dependence'],
['Shock × vulnerability product','NSCC Adjusted funding example: screening-period rho 0.430, later -0.143','The product has not yet been shown to beat stress or vulnerability alone']]),
'subsections':[
('How false conclusions are reduced',[
'Original event alerts use the 90th percentile of the previous 252 valid observations, with at least 126 historical values, and the threshold excludes the current day; quarterly stress takes the maximum of a predefined indicator over at least 45 valid days. The alert share outside designated event periods is only a false-alarm proxy, because not all real stress events are covered.',
'Same-quarter and next-quarter are analyzed separately: the former is closer to a concurrent diagnosis of business response, the latter checks persistence or lead relationships. Spearman rank correlation, BH multiple-testing correction, four-quarter block bootstrap and differencing/sub-period checks assess stability; none of them identify causation.',
'The original thresholds and event windows were fixed before this analysis, but the historical events were long public, so this is not a contemporaneous pre-registration. The supplemental tests were designed after seeing the original results; a better new result cannot be presented as an independent validation.'])]},

{'title':'Business response and internal vulnerability must be kept separate','paras':[
'Business response is the change in demand, burden or service performance after a shock; internal vulnerability is the buffer and capacity to absorb before the shock. Higher margin may mean risk management is responding, or may reflect scale or model changes. It neither automatically proves the business got worse nor that risk control succeeded.[P3, P5]'],
'table':(['Indicator or field','Main use','Conclusions that cannot be drawn directly'],[
['6.1.1 Quarter-end initial margin requirement and quarter-on-quarter change','Business scale and margin-demand response','Not an event-day loss; growth may also come from volume or rule changes'],
['6.6.1 Average daily VM and 6.7.1 maximum single day VM','Quarterly payment flow and peak burden; peak/average can be read together','Not DTCC revenue, loss or service failure'],
['6.8.1 Maximum single-day IM call','Largest aggregate shortfall relative to collateral on deposit and actual calls, including intraday','Not the largest increase in total margin requirement'],
['4.4.3 / 6.1.1','Vulnerability candidate: stress loss in excess of initial margin relative to quarter-end margin','The numerator is not total stress loss; often mismatched between T12m and the quarter-end date'],
['Stress payment obligations / quantified resources','Liquidity vulnerability candidate, with the cash and committed-resource subset listed separately','Resources are not all cash; a cross-date ratio above 1 does not prove a real shortfall'],
['18.2.2 Top-five member position share','Member concentration candidate reflecting potential concentrated exposure','Not market share and not a member default that has occurred']]),
'paras_after':[
'Vulnerability must be selected by“what was public at the time”rather than mechanically taking the t−1 quarter. For example, the 2026Q1 PQD catalog date is May 28, 2026, so at the start of Q2 the report cannot be claimed to be available. The catalog date is still only a proxy for first publication; historical original versions have not been fully verified.',
'For ITP, RDS, Asset Services, DAS, DDA, Data Services and Consulting, latency, failure rates, data quality, system capacity, vendor dependence or client concentration should come first; the margin ratios of clearing businesses must not be borrowed to fill their vulnerability.']},

{'title':'How one event leads to different assessments by business line','paras':[
'One event first forms a shock vector S across several channels, not a single“universal severity”. For example, a bank event may affect rates, credit and funding at once, but each channel needs its own market or factual evidence. Business exposure E decides whether a channel reaches that business; vulnerability V decides whether the business is less able to absorb it given that exposure.',
'When inputs share a common scale and scope and have enough evidence, channel-level priority can be studied as P(e,b,c)=100×S(e,c)×E(e,b,c)×V(b,c; a). e is the event, b the business line, c the channel and a the most recent state public at assessment time. This formula is a monitoring framework to be validated, not a fitted probability model. S×E together can be called the business-specific external shock, keeping the original“external shock × internal vulnerability”framework; if the shock already includes exposure, E should not be multiplied again.'],
'table':(['Assessment item','Specific question','Current handling rule'],[
['Relevance and exposure gate','Does the event involve this business line assets, members, regions, clients, systems or vendors?','Distinguish verified, logically related but unverified, insufficient evidence and not applicable; unknown is not treated as zero'],
['External shock S','How unusual is the channel relative to its own history, and what are its direction and duration?','Use predefined indicators and scales built only from past data; news counts cannot replace a shock'],
['Internal vulnerability V','What known buffer shortfalls or operational weaknesses existed before the shock?','Use only business-specific fields available at the time; if missing, no path score is produced'],
['Business consequence vector','Could it affect financials, margin/liquidity, processing quality or strategic opportunity?','Report direction, magnitude, time window and unit separately for each dimension; do not add them arbitrarily'],
['Evidence quality','Is each arrow supported by facts, exposure and actual outcomes?','Report evidence level, data coverage and intervals separately; do not blend them with stress into one score']]),
'paras_after':[
'Even if each business line gets a 0–100 score, the scores are not inherently comparable. Using each line own historical percentile compares how unusual each is, but 80 points does not correspond to the same economic loss. Only after exposure definitions, vulnerability scales and outcome scales are calibrated across business lines can a unified ranking be studied. The safer output today shows the original indicators, direction and evidence per business line, without forcing a risk ranking of the ten lines.',
'When the same event enters the system through several paths or reports, the event should be merged first and channel overlap checked. Channel weights cannot simply be set to correlation coefficients, and above all cannot be picked repeatedly from the highest full-sample correlations.']},

{'title':'The ten business lines need different outcome scales (1)','paras':['The table below compares business paths and data needs; these are not event impacts confirmed by this project. Public business scope supports the mechanism explanation; applicability and actual consequences of an event still need separate evidence.[P1, P4, S1, S4, S5]'],
'table':(['Business line and scope','Typical transmission path','What to look at for outcome and vulnerability'],[
['FICC Fixed income clearing\nGSD separate from MBSD','Treasury/repo or agency MBS shock → member positions, funding and payments → clearing resource needs','Outcome: margin, calls, payment burden, fails and volume. Vulnerability: available resources, concentration; MBSD also needs MBS-specific exposure.'],
['ECS Equity clearing and settlement\nNSCC separate from DTC','Equity/ETF activity, volatility or settlement rule changes → clearing payments and securities delivery','Outcome: NSCC margin and volume; DTC settlement fails/delays. Vulnerability is defined separately for clearing and settlement; entity financials are not ECS-only.'],
['RDS Reporting and derivatives services','Rule/field changes or trading activity → trade reporting, validation and lifecycle processing','Outcome: report rejections, corrections, timeliness and service availability. Vulnerability: data quality, client/region/system concentration; public repository totals are only an activity proxy.'],
['WIS Wealth and investment solutions','Fund flows, insurance or private-market changes → subscription/redemption and settlement processing','Outcome: volume, rejections, cash/instruction backlogs, product revenue. Vulnerability: channel and client concentration, operational capacity; industry fund assets are not WIS volume.'],
['ITP Institutional trade processing','T+1, trade surges or SSI problems → allocation, matching, affirmation and cut-offs','Outcome: matching/affirmation rates, exception rate, latency and backlog. Vulnerability: manual processing, SSI quality and connectivity dependence; CCP margin does not apply.']]),
'note':'Higher revenue or volume may be a business opportunity and may also add operational burden. The two directions should be recorded separately; volume growth must not be classified uniformly as“higher risk”or“better performance”.'},

{'title':'The ten business lines need different outcome scales (2)','table':(['Business line and scope','Typical transmission path','What to look at for outcome and vulnerability'],[
['Asset Services Asset services','Issuance, corporate action, tax or custody changes → eligibility, safekeeping records, payments and notices','Outcome: issuance processing, cut-off performance, payment/tax errors and reconciliation. Vulnerability: agent/issuer concentration, processing backlog; underwriting amounts are not revenue.'],
['DAS DTC Digital asset solutions','Securities tokenization rules or network changes → conversion and settlement links between traditional and on-chain assets','Outcome: tokenized securities volume, conversion/redemption failures, reconciliation and availability. Vulnerability: chain, custody and interface dependencies; BTC/ETH prices cannot replace its securities exposure.'],
['DDA Digital asset technology platform','Platform vulnerabilities, interoperability or vendor problems → platform/API and smart-contract workflows','Outcome: errors, latency, outages and client retention. Vulnerability: component, chain and vendor concentration; a public vulnerability does not prove the platform is actually affected.'],
['Data Services Data services','Upstream source or data rule changes → product processing, interfaces and delivery','Outcome: completeness, errors/revisions, publication latency, availability and subscription retention. Vulnerability: upstream dependence and validation capacity; underlying market volume is not data sales.'],
['Consulting Consulting services','Regulatory effective dates, T+1 or digital-asset adoption → client readiness and consulting demand','Outcome: project orders, backlog, delivery cycle, utilization and profit. Vulnerability: client concentration and staff capacity; regulatory news may bring opportunity and is not a risk loss.']]),
'paras_after':[
'Public material is currently not enough to build supervised-learning labels of the same quality for all ten business lines. We have historical financial and some operating data for FICC, NSCC and DTC, but most non-clearing lines lack continuous data on standalone revenue, error rates, capacity, service dependencies and client exposure. Listed here are fields still to be obtained, not internal data already in hand.',
'Expansion should set data priorities by business outcome: first obtain approved aggregate business indicators and exposures, then check whether they align with event timing. For lines with no real outcome labels, keep mechanism analysis and evidence cards first; indicators from other entities must not be used to fill in.']},

{'title':'Using one historical event to show business-by-business judgment','paras':[
'Take the SVB event during the March 2023 banking stress. Our fixed research window is March 8–17, which is not the only valid window for this event. Below is a summary of measured windows from frozen market data, not DTCC business losses.[P3]'],
'table':(['Channel candidate','Measured peak in the window','Relative to the original historical threshold'],[
['10 -year Treasury yield absolute daily change','23 bp','alert; alerts on 50% of 8 valid days'],
['Baa spread 20-day widening','41 bp','alert; alerts on 50% of 8 valid days'],
['SOFR−EFFR raw spread','0 bp','can still alert relative to its own negative historical baseline; this does not mean a severe repo funding shortage'],
['VIX','26.52','did not cross the original rolling 90% threshold in this window, which does not mean equity markets carried no risk']]),
'paras_after':['These results show that an event can be pronounced in rate and credit moves yet not show equal strength in the raw funding spread or the VIX threshold used. One cannot go from“a bank in trouble”directly to“every business line facing the same funding crisis”.'],
'table2':(['Business line','Path to track','Judgment possible today'],[
['GSD','Treasury revaluation → margin and member payments; check funding evidence separately','Channel related; actual positions and event-day calls still missing, so no specific loss can be attributed'],
['MBSD','Rate change → MBS duration/convexity and price → margin','Mechanism related; MBS-specific signal and exposure missing, so it does not get the same weight as GSD'],
['ECS','Equity activity and member payments → NSCC clearing/DTC settlement','Check equity and business outcomes separately; Treasury indicators cannot be borrowed to prove ECS was hurt'],
['ITP and RDS','Volatility and trade adjustments → affirmation, matching or reporting burden','Needs exception, backlog or reporting-quality data; volume growth alone does not prove failure'],
['The other six business lines','Verify one by one against each line own assets, processes, clients or platform dependencies','Without event-level outcomes, keep as to be verified rather than assigning a uniform zero or high score']]),
'note':'PQD quarterly peaks and T12m indicators cannot by themselves pinpoint the SVB event day. Even if same-quarter business indicators changed, they may include other events, scale and model adjustments.'},

{'title':'How comparable impacts and evidence are presented','paras':[
'Each event-business record stores at least: event ID, business line and legal entity, channel, evidence for each step of the chain, actual exposure, vulnerability available at assessment time, outcome dimension, direction, unit, observation window, reference baseline, data version and items to verify. Evidence status uses“known fact / mechanism inference / model estimate / not yet observed”to distinguish, without uncalibrated confidence probabilities.',
'When measuring business change, first report the change relative to that business own baseline, for example quarter-on-quarter margin change, percentage-point increase in fail rate, average latency or peak call as a share of known scale. If a reliable historical model exists, the actual change minus the conditional baseline estimate can also be reported; this residual is still not the causal effect of the event. Quantities in different units cannot be added directly.'],
'subsections':[('Teaching example to explain the arithmetic only',[
'Assume a shock S=0.80 on the same rate channel, and that E and V defined under a common rule are temporarily available. The inputs below are entirely hypothetical, neither actual DTCC data nor parameters trained by this project; they only show why the same event can lead to different priorities.'])],
'table':(['Hypothetical business line','S','E','V','Example priority 100×S×E×V'],[
['GSD','0.80','0.90','0.60','43.2'],['MBSD','0.80','0.70','0.80','44.8'],['ECS NSCC','0.80','0.40','0.50','16.0']]),
'paras_after':[
'In this hypothetical, MBSD has lower exposure but higher vulnerability, so its product is slightly higher. This is only framework arithmetic; it does not show that MBSD actual risk is higher than GSD, and 44.8 must not be read as a 44.8% loss probability. When real E or V is missing, a real system should show“not scored yet”.',
'Delivered cards should show both direction and evidence, for example“margin needs may rise; event-day business evidence insufficient; member exposure to be verified”, rather than a single total score. Financial burden, operational stress, service quality and business opportunity are shown in separate columns, so favorable revenue and adverse operating stress do not offset each other.']},

{'title':'Implementation order and evidence index','subsections':[
('Next-stage implementation order',[
'Step one: maintain the existing shared database and daily collection, and add event IDs and human review of business relevance. Step two: request approved aggregate exposure, service quality and business outcomes using the ten-line list, keeping the historical versions available at the time.',
'Step three: freeze outcome variables, windows and thresholds, run time-ordered validation on new unseen data, and compare baseline, external-only, vulnerability-only, additive and interaction terms. Test for stable incremental value before discussing weights and cross-business scales. Step four: only paths that meet the bar enter quantitative monitoring; other paths keep qualitative evidence and gaps.',
'Daily updates and research training are two separate jobs. GitHub updates the data daily and republishes the full project package; it does not retrain historical models automatically, nor turn new news into confirmed business impact automatically.']),
('Local evidence files',[
'[P1] reports/FICC_FICC_Nine_Transmission_Chains.docx; data_refresh_2026_10_14/business_requirements.json.',
'[P2] risk_business_ml/models/model_manifest.json; results/model_comparison.csv; Analysis_Results_and_Usage_Guide_EN.md.',
'[P3] risk_business_ml/event_vulnerability_tests_2026_10_06/analysis_plan.json; results/event_detail.csv, event_screen.csv, pqd_lagged_spearman.csv and interaction_vs_persistence_baseline.csv.',
'[P4] risk_business_ml/risk_category_expansion/results/expanded_analysis_summary.json; data/risk_taxonomy.csv.',
'[P5] risk_business_ml/feedback_revision_report_2026_10_06/results/analysis_summary.json; report_content.json; data/response_cell_evidence.csv.',
'[P6] capstone_database/schema.sql, update.py, sources.json; repository .github/workflows/daily-data.yml. The relative paths above use Capstone_Project as the root.'])],
'sources':True,'note':'The numbers in this report come from reviewing the existing files above; no models were retrained or results reselected to write the report.'}
]

EN = [
{'title':'Project purpose and delivery boundary','paras':[
'We are building a risk-intelligence workflow that explains how external events may affect different DTCC businesses. Public news, market series and business disclosures are the inputs. The intended output is an evidence-backed event-by-business assessment: the potential transmission route, the outcome to monitor and the facts that remain unknown.',
'A headline should not immediately become the same risk score for every business. We first establish the event, check its connection to a specific business, asset, member or provider, and separate the external shock, business exposure, internal vulnerability and observed business response. Models and statistical tests constrain those judgments; they do not replace business mechanisms or event evidence.',
'Prepared October 15, 2026. Model and PQD tests still use frozen observations through 2026Q2. The public-data refresh and shared database were updated and verified in the cloud on October 14. The preparation date does not mean all data extend through October 15 or that models were retrained today.'],
'table':(['Stage','Work already completed','What remains'],[
['Public data','Collection prototype, shared database, provenance, source mappings for ten businesses and daily GitHub workflow','Manual checks for dynamic disclosure directories and some webpages'],
['Business logic','Nine FICC transmission chains; business scope and data requirements for ten lines','Event-level exposure, workload and service-quality evidence'],
['Training and testing','Ridge comparisons, risk-family expansion, event screening, PQD associations and supplemental tests','Stable performance on genuinely new periods and causal identification'],
['Impact assessment','Interpretable monitoring framework and candidate indicators','Reliable cross-business calibration and automated event attribution']]),
'note':'Read the overall workflow first, then the supporting data and models, and finally the cross-business comparison and event example.'},

{'title':'End to end workflow','figure':True,'note':'Blue denotes existing data or research steps. Dashed gray denotes assessment modules still requiring integration or validation. Tests have been run; that does not mean the indicators, transmission pathways or risk scores have passed validation.'},

{'title':'Data inputs and processing','paras':[
'We separate four types of input and preserve their actual frequencies. News describes what happened; markets describe changes in the external environment; business outcomes describe the response; risk buffers describe capacity before the shock. These layers cannot substitute for one another. [P1–P4]'],
'table':(['Layer','Inputs used or collected','Processed output'],[
['Public information','Federal Reserve, SEC, CFTC, ECB and BIS; DTCC notices; ESMA, FCA and Federal Register','Titles, summaries, sources and times; events and business tags awaiting review'],
['External markets','FRED funding rates, Treasury yields, VIX and credit spreads; industry and public technology-event inputs','Economically defined funding, rates, credit, equity and other channel features'],
['Business responses','PQD and financial disclosures, FICC daily/monthly activity, ECS/ITP monthly snapshots, underwriting and RDS reports','Outcome series separated by entity, service, period and unit'],
['Internal state','Already-public margin, payment obligations, liquidity resources and member concentration','Business-specific vulnerability candidates; unavailable fields remain missing']]),
'subsections':[
('Cleaning and storage rules',[
'Fetch each shared source once and link it to multiple businesses. Document deduplication and event consolidation are separate: one canonical URL usually identifies one document; different reports should share an event ID only after matching the entity, time and event facts, not merely keywords.',
'Keep publication, event, effective, observation, first-collection and revision times separate. A date-only source must not receive an invented UTC timestamp. Missing is not zero; quarterly values do not become daily business labels through forward filling.',
'Standardize monetary units and distinguish quarterly flows from cumulative financial totals. Align calendar quarters before calculating changes. Preserve raw values, definitions, cells/pages, URLs and hashes. Revisions create new versions rather than erase evidence.']),
('Information availability',[
'A daily feature can use only information already public at assessment time. A complete quarterly maximum is known only after quarter-end; it cannot be inserted into an event-day forecast within that quarter.'])]},

{'title':'Logic chains and transmission pathways','paras':[
'A logic chain explains why a relationship is plausible. A transmission pathway identifies the specific objects and operational steps through which a shock could change an outcome. Use: event → risk channel → affected member or asset → service process → observable outcome. Attach evidence and gaps to every arrow. Define this logic before feature selection and training; do not create a causal story after seeing a correlation.',
'For example, repo funding pressure may make financing harder for a relevant member, increase margin or settlement-payment pressure, and, if payment delay or default occurs, increase GSD contingency-liquidity needs. A market spread supports only the first step. Membership, payment capacity and actual resource demands require separate evidence. [S1, P1]'],
'table':(['Existing FICC chain','Business and intermediate route','Outcome to verify'],[
['1 Treasury volatility','GSD: repricing → positions and liquidation exposure → margin response','Margin, calls and stress exposure; not automatically a loss'],
['2 Repo funding pressure','GSD: member financing → margin and settlement payments','Payment obligations, funding sources and coverage'],
['3 Institution deterioration','GSD/MBSD: verify clearing relationship → ability to perform','Actual exposure, failed payments and default-management evidence'],
['4 Agency MBS changes','MBSD: prices, duration, convexity and prepayment → MBS exposure','MBS-specific signals and margin response'],
['5 Rule changes','GSD and others: scope/effective date → access and processing changes','Activity, implementation workload and readiness'],
['6 Activity/member growth','GSD/MBSD: scale and concentration → capacity/resource needs','Volumes, concentration, quality and resources'],
['7 Critical service disruption','GSD/MBSD: verify dependency → processing or settlement disruption','Availability, latency, backlog and recovery time'],
['8 MBS data/notice problems','MBSD: data or pool notices → matching and delivery','Corrections, unmatched items, timeliness and fails'],
['9 Clearing competition','GSD: customer adoption and alternatives → pricing/share/scale','Actual migration, market share and revenue evidence']]),
'note':'These are nine mechanism hypotheses, not nine successfully trained models. Growth, rule changes and competitor news are not inherently losses.'},

{'title':'How the historical models were trained','paras':[
'The first-stage models examine business-metric associations; they are not news-text classifiers. We trained separate Ridge regressions by entity and target. Ridge is a linear model with coefficient shrinkage, used to reduce instability from small samples and correlated features. It tests whether risk proxies add information, not whether a news item caused a loss. [P2, S3]',
'The baseline uses the previous quarter’s business change and quarter-of-year controls. The augmented model adds six risk proxies: volatility change, rate repricing, credit-condition change, funding spread, regulatory-announcement activity and monetary-policy-announcement activity. Counts measure communication activity rather than severity.',
'There are 13 entity–target series: revenue growth and margin changes for FICC, NSCC and DTC, plus clearing trade-side and notional growth for GSD and MBSD. NSCC and DTC are legal-entity measures; they must not be pooled into invented standalone ECS revenue.'],
'table':(['Step','Implementation','Purpose'],[
['Define targets','Observed quarterly growth or percentage-point changes; no fabricated missing targets','Ask a specific observable question'],
['Time split','Training ends 2025Q2; original holdout is 2025Q3–2026Q2','Preserve temporal order'],
['Tune parameters','Four ordered validation windows inside training; alpha candidates 1, 10, 100','Keep holdout errors out of tuning'],
['Fit preprocessing','Scaling and necessary lag-control imputation fitted within each training fold','Prevent future-information leakage'],
['Compare fairly','Augmented and baseline models use the same target and periods; evaluate MAE','Measure incremental information']]),
'paras_after':[
'Five of 13 targets had lower holdout mean absolute error (MAE), but each target had only 2–4 usable test quarters. Current-vintage histories and same-quarter risk features make this a retrospective conditional-association experiment, not a verified real-time forecasting backtest. Later periods already examined cannot become a new blind test set.',
'Event-level modeling would require reviewed event–business labels, exposure and vulnerability available at the time, defined outcome windows and more frequent business results. A validated news-impact classifier or loss predictor covering all ten businesses has not yet been trained.']},

{'title':'What the validation establishes','paras':[
'Event tests ask whether an indicator responds during known stress windows. Business-association tests ask whether it co-moves with the corresponding business outcome. A market alarm is not evidence of actual business damage. [P3–P5]'],
'table':(['Study','Verified result','Interpretation'],[
['12-family expansion','20 features; 482 same/next-quarter associations; none pass exploratory FDR 5%','Broader coverage, without stable established relationships'],
['Daily event screening','Four of seven candidates pass the original event gate','Detection in selected windows, not business-impact validation'],
['Original next-quarter PQD test','No GSD/MBSD candidate passes both gates; two NSCC funding candidates pass only initial screening','NSCC intervals cross zero and BH does not pass'],
['Supplemental response tests','882 records; 48 full-sample ordinary-BH passes, but zero in the earlier sample','Post-result extension with instability; ordinary p-values do not fully handle serial dependence'],
['Shock × vulnerability','NSCC adjusted-funding example: selection rho 0.430; later rho -0.143','The product has not shown a stable advantage']]),
'subsections':[
('Controls against misleading conclusions',[
'The original daily threshold is the 90th percentile of 252 preceding valid observations, with at least 126 values, excluding today. Quarterly stress uses the prespecified maximum with at least 45 valid days. Non-designated-event alarms are only a false-alarm proxy because event labels are incomplete.',
'Same-quarter and next-quarter relationships are separate. The former is closer to contemporaneous response; the latter examines persistence or lead relationships. Spearman ranks, BH adjustment, four-quarter block bootstrap, differences and sample splits assess robustness; none identifies causality.',
'Original windows and gates were fixed before this analysis, after the historical events were already public; they were not preregistered at event time. Supplemental tests were designed after reviewing earlier results and must not be described as an independent validation because they look better.'])]},

{'title':'Separate business response from vulnerability','paras':[
'A response is a change in demand, workload or service performance after a shock. Vulnerability describes buffers and capacity beforehand. Higher margin can reflect risk management, scale or model changes. It does not automatically mean worse performance or successful risk control. [P3, P5]'],
'table':(['Measure','Use','What it does not establish'],[
['6.1.1 quarter-end IM and its change','Margin demand and scale response','Not an event-day loss; activity/rules can change it'],
['6.6.1 average VM; 6.7.1 peak daily VM','Quarterly payment flow and peak burden; inspect peak/average too','Not DTCC revenue, realized loss or service failure'],
['6.8.1 peak daily IM call','Largest aggregate deficit over deposited collateral and actual calls, including intraday','Not the largest increase in total margin required'],
['4.4.3 / 6.1.1','Stress loss beyond IM relative to quarter-end IM; a vulnerability candidate','Not total gross stress loss; T12m/quarter-end timing can differ'],
['Stress payments / quantified resources','Liquidity-vulnerability candidate; retain cash/commitment subset','Resources are not all cash; a cross-date ratio above one is not an actual shortfall'],
['18.2.2 top-five open-position share','Member-concentration candidate','Not market share or observed member default']]),
'paras_after':[
'Use the latest disclosure already public at assessment time, not automatically quarter t−1. For example, the 2026Q1 PQD listing date is May 28, 2026, so its availability cannot be assumed at the start of Q2. Listing dates remain proxies for first availability; original historical vintages are not fully verified.',
'ITP, RDS, Asset Services, DAS, DDA, Data Services and Consulting require measures such as delays, errors, capacity, data quality, provider dependence or customer concentration. CCP margin ratios cannot substitute for their missing vulnerabilities.']},

{'title':'Assess one event differently by business','paras':[
'First represent the event as a vector of channel shocks S rather than a universal severity number. A banking event can affect rates, credit and funding differently; each channel requires evidence. Exposure E determines whether the channel connects to the business. Vulnerability V describes capacity to absorb the shock, conditional on exposure.',
'Where scope, evidence and common scales are sufficient, a candidate channel-level priority is P(e,b,c)=100×S(e,c)×E(e,b,c)×V(b,c; a). Here e is the event, b the business, c the channel and a the latest state public by assessment time. This is a framework to test, not a fitted probability model. S×E can represent the business-specific external shock, preserving the original shock×vulnerability framework. Do not multiply by E again if exposure is already embedded in the shock.'],
'table':(['Component','Question','Current rule'],[
['Relevance and exposure gate','Does the event involve the business’s assets, members, geography, customers, systems or providers?','Separate verified, plausibly relevant, insufficient evidence and not applicable; unknown is not zero'],
['External shock S','How unusual, directional and persistent is the channel movement?','Use prespecified measures and past-only scales; article counts are not severity'],
['Vulnerability V','What known pre-event buffer or operational weakness matters?','Use business-specific, already-available fields; no score if a required input is missing'],
['Outcome vector','Financial burden, margin/liquidity, service quality or strategic opportunity?','Report directions, magnitudes, horizons and units separately'],
['Evidence quality','What supports each arrow and the actual outcome?','Report evidence status, coverage and uncertainty separately from pressure']]),
'paras_after':[
'A 0–100 range does not make scores comparable. Within-business percentiles describe relative unusualness, not equal economic losses. Cross-business ranking requires calibrated exposure definitions, vulnerability scales and outcome anchors. For now, report business-specific measures, directions and evidence rather than force a ranking of all ten.',
'Consolidate multiple reports into an event and check overlapping pathways before aggregation. Do not assign channel weights directly from correlations or repeatedly select the highest full-sample association.']},

{'title':'Business specific pathways and measures Part one','paras':['These are mechanism and data-requirement comparisons, not established event impacts. Official business scope supports interpretation; event relevance and consequences need separate evidence. [P1, P4, S1, S4, S5]'],
'table':(['Business and scope','Typical pathway','Outcomes and vulnerabilities'],[
['FICC fixed income\nGSD/MBSD separate','Treasury/repo or agency MBS shock → positions, financing and payments → clearing resources','Outcomes: margin, calls, payment burden, fails and volume. Vulnerability: resources and concentration; MBSD also needs MBS exposure.'],
['ECS equity clearing/settlement\nNSCC/DTC separate','Equity/ETF activity, volatility or settlement-rule change → payments and securities delivery','NSCC margin/activity; DTC fails/delays. Define clearing and settlement vulnerability separately; entity financials are not pure ECS results.'],
['RDS repository and derivatives','Rule/field change or trading activity → reporting, validation and lifecycle processing','Rejections, corrections, timeliness and uptime. Vulnerability: data quality and customer/jurisdiction/system concentration; public aggregates are activity proxies.'],
['WIS wealth and investment','Fund flows, insurance/private-market change → subscription/redemption and settlement processing','Volumes, rejects, cash/instruction backlog and product revenue. Vulnerability: channel/customer concentration and capacity; industry assets are not WIS volume.'],
['ITP institutional processing','T+1, a trading surge or SSI errors → allocation, matching, affirmation and deadlines','Match/affirmation rates, exceptions, latency and backlog. Vulnerability: manual processes, SSI quality and connectivity; CCP margin is inapplicable.']]),
'note':'Revenue or volume growth can create commercial opportunity and operational workload at the same time. Record these directions separately.'},

{'title':'Business specific pathways and measures Part two','table':(['Business and scope','Typical pathway','Outcomes and vulnerabilities'],[
['Asset Services','Issuance, corporate actions, tax or custody change → eligibility, records, payments and notices','Processing volume, deadline compliance, payment/tax errors and reconciliation. Vulnerability: issuer/agent concentration and backlog; underwriting value is not revenue.'],
['DAS DTC digital asset solutions','Tokenized-securities rules/network change → conversion and connection to traditional settlement','Tokenized securities volume, conversion/redemption fails, reconciliation and uptime. Vulnerability: chain/custody/interfaces; BTC/ETH do not measure these securities’ exposure.'],
['DDA digital asset technology','Vulnerability, interoperability or provider issue → platform/API and smart-contract workflow','Errors, latency, interruption and retention. Vulnerability: component, chain and provider concentration; a public CVE does not prove exposure.'],
['Data Services','Upstream source or data-rule change → product processing, APIs and delivery','Completeness, errors/revisions, delay, uptime and retention. Vulnerability: upstream dependence and validation capacity; market volume is not data sales.'],
['Consulting','Regulatory deadlines, T+1 or digital adoption → client readiness and advisory demand','Orders, backlog, delivery time, utilization and profit. Vulnerability: client concentration/staff capacity; regulatory news may be opportunity rather than loss.']]),
'paras_after':[
'Public information does not supply equally strong supervised-learning labels for all ten businesses. Historical FICC, NSCC and DTC financials and selected operations are available, but most other lines lack continuous independent revenue, quality, capacity, dependency and exposure measures. The table identifies requested fields, not internal data already obtained.',
'Prioritize approved aggregate business outcomes and exposure, then test alignment with event time. Where actual labels are unavailable, retain mechanisms and evidence cards; do not substitute another entity’s measures.']},

{'title':'One historical event with different business implications','paras':[
'Consider SVB-related banking stress in March 2023. Our fixed research window is March 8–17, not the only defensible window. These are observed market summaries from the frozen inputs, not DTCC business losses. [P3]'],
'table':(['Candidate channel','Observed window peak','Original historical threshold'],[
['Absolute daily 10-year yield change','23 bp','Alarm on 50% of eight valid days'],
['20-day Baa spread widening','41 bp','Alarm on 50% of eight valid days'],
['Raw SOFR−EFFR spread','0 bp','Can alarm against its own negative historical baseline; not evidence of severe repo funding scarcity'],
['VIX','26.52','Does not cross the original rolling 90th-percentile threshold in this window; not proof of no equity risk']]),
'paras_after':['One event can register strongly in rates and credit changes without equivalent intensity in the raw funding spread or selected VIX threshold. A bank failure does not establish the same funding crisis for every business.'],
'table2':(['Business','Route to investigate','Current evidence boundary'],[
['GSD','Treasury repricing → margin and member payments; examine funding separately','Relevant channel; event-day positions/calls are missing, so no attributed loss'],
['MBSD','Rates → MBS duration/convexity and prices → margin','Plausible mechanism; MBS-specific signals/exposure are missing; no identical GSD weight'],
['ECS','Equity activity and payments → NSCC clearing/DTC settlement','Need equity and business outcomes; Treasury indicators do not establish ECS harm'],
['ITP and RDS','Volatility/trade adjustments → processing or reporting workload','Need exceptions, backlog or reporting-quality evidence; volume alone is not failure'],
['Other six lines','Check their own assets, processes, customers or platform dependencies','Retain unresolved relevance where event-level results are absent; no automatic zero or high score']]),
'note':'Quarterly peaks and T12m PQD measures cannot isolate the SVB event day. Same-quarter changes can include other events, scale and model adjustments.'},

{'title':'Report comparable outcomes and evidence','paras':[
'Each event–business record should retain the event ID, business/entity, channel, evidence for every step, actual exposure, vulnerability available at assessment time, outcome dimension, direction, units, horizon, baseline, data vintage and open questions. Distinguish observed fact, mechanism inference, model estimate and not yet observed; do not invent confidence probabilities.',
'Start with changes relative to that business’s baseline: margin growth, percentage-point changes in failure rates, latency, or peak calls divided by a known scale. If a reliable conditional model exists, also report observed minus baseline-estimated change. That residual is not a causal event effect. Incompatible units cannot be added.'],
'subsections':[('Illustrative arithmetic only',[
'Assume a common rate-channel shock S=0.80 and hypothetical E/V values defined on a common scale. These are invented teaching inputs, not actual DTCC observations or fitted parameters. They only show why one event can produce different candidate priorities.'])],
'table':(['Hypothetical business','S','E','V','100×S×E×V'],[
['GSD','0.80','0.90','0.60','43.2'],['MBSD','0.80','0.70','0.80','44.8'],['ECS NSCC','0.80','0.40','0.50','16.0']]),
'paras_after':[
'Under these assumptions, MBSD’s lower exposure is outweighed by higher vulnerability. This is framework arithmetic only: it does not establish that actual MBSD risk exceeds GSD risk, and 44.8 is not a 44.8% loss probability. Missing real E or V should produce “not scored.”',
'A practical card should say, for example, “margin demand may increase; event-day business evidence is insufficient; member exposure needs verification,” rather than show only a total score. Financial burden, operational pressure, service quality and commercial opportunity belong in separate fields.']},

{'title':'Implementation sequence and evidence index','subsections':[
('Next implementation steps',[
'First maintain the database/daily collection and add event IDs and reviewed business relevance. Next obtain approved aggregate exposure, service-quality and business-outcome histories for each line, preserving versions actually available at the time.',
'Then freeze outcomes, windows and gates. Use genuinely new periods for chronological comparisons of baseline, external-only, vulnerability-only, additive and interaction models. Establish stable incremental value before choosing weights or a common cross-business scale. Quantify only supported pathways; retain qualitative evidence and gaps for the rest.',
'Daily refresh and research training are different jobs. GitHub updates the data and republishes the complete package; it does not automatically retrain models or turn new headlines into confirmed impacts.']),
('Local evidence files',[
'[P1] reports/FICC_Nine_Transmission_Chains.docx; data_refresh_2026_10_14/business_requirements.json.',
'[P2] risk_business_ml/models/model_manifest.json; results/model_comparison.csv; Analysis_Results_and_Usage_Guide_EN.md.',
'[P3] risk_business_ml/event_vulnerability_tests_2026_10_06/analysis_plan.json; results/event_detail.csv, event_screen.csv, pqd_lagged_spearman.csv and interaction_vs_persistence_baseline.csv.',
'[P4] risk_business_ml/risk_category_expansion/results/expanded_analysis_summary.json; data/risk_taxonomy.csv.',
'[P5] risk_business_ml/feedback_revision_report_2026_10_06/results/analysis_summary.json; report_content.json; data/response_cell_evidence.csv.',
'[P6] capstone_database/schema.sql, update.py and sources.json; repository .github/workflows/daily-data.yml. Relative paths use Capstone_Project as root.'])],
'sources':True,'note':'Figures above were checked against existing artifacts. Preparing this report did not retrain models or reselect results.'}
]

SOURCES=[
 ('S1','DTCC Clearing and Settlement Services','https://www.dtcc.com/products-and-services/clearing-settlement-services'),
 ('S2','CPMI IOSCO Public Quantitative Disclosure Standards','https://www.bis.org/publications/public-quantitative-disclosure-standards-central-counterparties'),
 ('S3','scikit learn Ridge documentation','https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html'),
 ('S4','DTCC Trade Processing Solutions','https://www.dtcc.com/products-and-services/trade-processing-solutions'),
 ('S5','DTCC Repository and Derivatives Services','https://www.dtcc.com/products-and-services/repository-derivatives-services'),
 ('S6','DTCC Asset Services','https://www.dtcc.com/products-and-services/asset-services'),
]

GLOSSARY=[
['DTCC','Depository Trust and Clearing Corporation','Depository and clearing group'],
['FICC','Fixed Income Clearing Corporation','Fixed Income Clearing Corporation'],
['GSD','Government Securities Division','Government Securities Division'],
['MBSD','Mortgage Backed Securities Division','Mortgage-Backed Securities Division'],
['ECS','Equity Clearing and Settlement','Equity clearing and settlement business scope'],
['NSCC','National Securities Clearing Corporation','National Securities Clearing Corporation'],
['DTC','Depository Trust Company','Depository Trust Company'],
['RDS','Repository and Derivatives Services','Repository and derivatives services'],
['WIS','Wealth and Investment Solutions','Wealth and investment solutions'],
['ITP','Institutional Trade Processing','Institutional trade processing'],
['DAS','DTC Digital Asset Solutions','DTC Digital asset solutions'],
['DDA','DTCC Digital Assets','Digital asset technology platform business'],
['FRED','Federal Reserve Economic Data','Federal Reserve economic data platform'],
['PQD','Public Quantitative Disclosures','Public quantitative disclosures'],
['CCP','Central Counterparty','Central counterparty'],
['IM / VM','Initial Margin / Variation Margin','Initial margin and variation margin'],
['SOFR','Secured Overnight Financing Rate','Secured overnight financing rate'],
['EFFR','Effective Federal Funds Rate','Effective federal funds rate'],
['VIX','Cboe Volatility Index','Equity option implied volatility index'],
['MBS / SSI','Mortgage Backed Securities / Standing Settlement Instructions','Mortgage-backed securities and standing settlement instructions'],
['MAE / BH','Mean Absolute Error / Benjamini Hochberg','Mean absolute error and multiple-testing correction method'],
]
CN.append({'title':'Abbreviations and terms','table':(['Abbreviation','Full name','Meaning in this report'],GLOSSARY),
           'note':'The ten business lines, twelve candidate risk families, nine FICC transmission chains and seven market indicators are classifications at different levels and must not be combined into one count.'})
EN.append({'title':'Abbreviations and terminology','table':(['Term','Full name','Meaning in this report'],[
 [r[0],r[1],{'DTCC':'Group','FICC':'Fixed-income CCP','GSD':'Government securities clearing','MBSD':'Agency MBS clearing','ECS':'Business-line scope','NSCC':'Equity clearing entity','DTC':'Settlement/custody entity','RDS':'Repository/derivatives business','WIS':'Wealth/fund services','ITP':'Trade-processing business','DAS':'DTC digital-securities service','DDA':'Digital-asset technology business','FRED':'Market data platform','PQD':'Quantitative disclosure','CCP':'Central counterparty','IM / VM':'Margin/payment measures','SOFR':'Secured overnight benchmark','EFFR':'Federal funds benchmark','VIX':'Equity implied volatility','MBS / SSI':'Asset / settlement instructions','MAE / BH':'Prediction error / test adjustment'}[r[0]]] for r in GLOSSARY]),
           'note':'Ten businesses, twelve risk families, nine FICC logic chains and seven market indicators describe different classification levels.'})
