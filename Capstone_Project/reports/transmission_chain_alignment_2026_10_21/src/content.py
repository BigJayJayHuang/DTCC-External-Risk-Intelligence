"""Bilingual chain definitions and explicit mappings from the frozen v1 records."""

def bi(cn, en):
    return {'CN': cn, 'EN': en}

CHAINS = []

def add(cid, legacy, world, mechanism, process, indicator, group=None):
    CHAINS.append(dict(chain_id=cid, namespace='team' if cid.startswith('TEAM-') else 'supplied_reference',
        legacy_ids=legacy, world_event=world, mechanism=mechanism, dtcc_process=process,
        indicator_to_watch=indicator, display_group=group or cid))

# FICC. Actual default and clearing-bank failures are split from their broader v1 parents.
add('FICC-GSD-01', ['FICC-GSD-01'],
    bi('Treasury selloff or sharp yield swings.', 'Treasury selloff or sharp yield swings.'),
    bi("Larger price moves on members' cleared positions change required margin.", "Larger price moves on members' cleared positions change required margin."),
    bi('GSD margin requirements.', 'GSD margin requirements.'),
    bi('Absolute daily changes in the 10-year Treasury yield; GSD PQD 6.1.1 quarter-over-quarter.', 'Absolute daily changes in the 10-year Treasury yield; GSD PQD 6.1.1 quarter-over-quarter.'))
add('FICC-GSD-02', ['FICC-GSD-02'],
    bi('Repo rates spike or short-term funding tightens.', 'Repo rates spike or short-term funding tightens.'),
    bi("Members' funding costs rise, making daily settlement payments harder to fund.", "Members' funding costs rise, making daily settlement payments harder to fund."),
    bi('GSD settlement payments and liquidity.', 'GSD settlement payments and liquidity.'),
    bi('Quarter-end-adjusted SOFR−EFFR; OFR GCF−DVP is an indirect market response only.', 'Quarter-end-adjusted SOFR−EFFR; OFR GCF−DVP is an indirect market response only.'))
add('FICC-GSD-03', ['FICC-GSD-03'],
    bi('Treasury central clearing deadlines approach, are extended, or change.', 'Treasury central clearing deadlines approach, are extended, or change.'),
    bi('Firms onboard to meet the rule, including through Sponsored clearing, changing onboarding demand and volume.', 'Firms onboard to meet the rule, including through Sponsored clearing, changing onboarding demand and volume.'),
    bi('GSD onboarding and Sponsored volume.', 'GSD onboarding and Sponsored volume.'),
    bi('Official SEC milestones; Sponsored activity; actual onboarding counts.', 'Official SEC milestones; Sponsored activity; actual onboarding counts.'))
add('FICC-GSD-04', ['FICC-GSD-04'],
    bi('A bank or dealer member is downgraded, reports losses, or deteriorates in credit without a confirmed default.', 'A bank or dealer member is downgraded, reports losses, or deteriorates in credit without a confirmed default.'),
    bi('Higher member default risk increases surveillance and default-management preparedness; an actual default routes to GSD-06.', 'Higher member default risk increases surveillance and default-management preparedness; an actual default routes to GSD-06.'),
    bi('FICC member credit surveillance and default-management preparedness.', 'FICC member credit surveillance and default-management preparedness.'),
    bi('Named-member ratings, outlooks, and disclosures; Baa spreads provide macro context only.', 'Named-member ratings, outlooks, and disclosures; Baa spreads provide macro context only.'))
add('FICC-GSD-06', ['FICC-GSD-04'],
    bi('A GSD clearing member actually defaults or FICC ceases to act for it.', 'A GSD clearing member actually defaults or FICC ceases to act for it.'),
    bi("FICC applies the defaulting member's resources; any remaining shortfall is handled under loss-allocation rules and may involve surviving members' Clearing Fund deposits.", "FICC applies the defaulting member's resources; any remaining shortfall is handled under loss-allocation rules and may involve surviving members' Clearing Fund deposits."),
    bi('GSD loss allocation and Clearing Fund mutualization.', 'GSD loss allocation and Clearing Fund mutualization.'),
    bi('Named-member default and cease-to-act notices; actual resource use and shortfalls.', 'Named-member default and cease-to-act notices; actual resource use and shortfalls.'))
add('FICC-MBSD-01', ['FICC-MBSD-01'],
    bi('Mortgage rates jump or MBS spreads widen.', 'Mortgage rates jump or MBS spreads widen.'),
    bi('TBA price swings change marked-to-market positions and affect variation margin and margin requirements.', 'TBA price swings change marked-to-market positions and affect variation margin and margin requirements.'),
    bi('MBSD margin and variation margin.', 'MBSD margin and variation margin.'),
    bi('Weekly changes in the PMMS mortgage-rate-minus-Treasury proxy; MBSD PQD 6.7.1.', 'Weekly changes in the PMMS mortgage-rate-minus-Treasury proxy; MBSD PQD 6.7.1.'))
add('FICC-GSD-08', ['FICC-GSD-06'],
    bi('A clearing bank performing a GSD settlement role has an operational or credit problem.', 'A clearing bank performing a GSD settlement role has an operational or credit problem.'),
    bi('Securities delivery and Fedwire payment through that bank cannot complete on time, interrupting the affected GSD settlement.', 'Securities delivery and Fedwire payment through that bank cannot complete on time, interrupting the affected GSD settlement.'),
    bi('GSD securities settlement via clearing banks.', 'GSD securities settlement via clearing banks.'),
    bi('Verified clearing-bank role and incident notices; Fedwire status; direct GSD settlement evidence.', 'Verified clearing-bank role and incident notices; Fedwire status; direct GSD settlement evidence.'))
add('TEAM-FICC-01', ['FICC-GSD-05'],
    bi('A competitor such as CME or ICE launches Treasury clearing services, features, or onboarding.', 'A competitor such as CME or ICE launches Treasury clearing services, features, or onboarding.'),
    bi('Customers may choose competing services; migration or comparable volume evidence is needed to assess changes in FICC share.', 'Customers may choose competing services; migration or comparable volume evidence is needed to assess changes in FICC share.'),
    bi('GSD new-business acquisition and competitive position.', 'GSD new-business acquisition and competitive position.'),
    bi('Competitor disclosures, actual cleared volumes, and customer migration; approval alone is insufficient.', 'Competitor disclosures, actual cleared volumes, and customer migration; approval alone is insufficient.'))
add('TEAM-FICC-02', ['FICC-GSD-06'],
    bi('A GSD member or its vendor suffers a cyberattack or system outage.', 'A GSD member or its vendor suffers a cyberattack or system outage.'),
    bi('If the incident impairs that member\'s GSD connection, submissions, or obligations, trade submission or settlement may be delayed.', 'If the incident impairs that member\'s GSD connection, submissions, or obligations, trade submission or settlement may be delayed.'),
    bi('GSD member submissions and settlement; clearing-bank disruptions route separately to GSD-08.', 'GSD member submissions and settlement; clearing-bank disruptions route separately to GSD-08.'),
    bi('Named-member incidents and evidence of GSD dependencies; direct service notices.', 'Named-member incidents and evidence of GSD dependencies; direct service notices.'))
add('TEAM-FICC-03', ['FICC-MBSD-02'],
    bi('A substantive change occurs in GSE conservatorship, privatization, or agency-MBS guarantees.', 'A substantive change occurs in GSE conservatorship, privatization, or agency-MBS guarantees.'),
    bi('Changes in guarantee expectations or trading conventions may alter agency-MBS pricing and TBA activity, affecting MBSD clearing and risk parameters.', 'Changes in guarantee expectations or trading conventions may alter agency-MBS pricing and TBA activity, affecting MBSD clearing and risk parameters.'),
    bi('MBSD TBA clearing activity and related risk parameters.', 'MBSD TBA clearing activity and related risk parameters.'),
    bi('Official reform milestones, TRACE agency-MBS activity, and direct MBSD responses.', 'Official reform milestones, TRACE agency-MBS activity, and direct MBSD responses.'))

# ECS. Distinct processes remain separate even when they share an external event.
add('ECS-NSCC-01', ['ECS-NSCC-01B'],
    bi('A sharp equity selloff or large price swings.', 'A sharp equity selloff or large price swings.'),
    bi('Daily mark-to-market payments change sharply, requiring members to move more cash that day.', 'Daily mark-to-market payments change sharply, requiring members to move more cash that day.'),
    bi('NSCC variation margin.', 'NSCC variation margin.'),
    bi('VIX; peak-to-average daily VM; VIX jump remains exploratory.', 'VIX; peak-to-average daily VM; VIX jump remains exploratory.'), 'NSCC_VM_LIQUIDITY')
add('ECS-NSCC-02', ['ECS-NSCC-03B'],
    bi('Short-term funding tightens and brokers face higher funding costs.', 'Short-term funding tightens and brokers face higher funding costs.'),
    bi('Brokers have less spare cash for daily payments, making variation margin and settlement payments harder to fund.', 'Brokers have less spare cash for daily payments, making variation margin and settlement payments harder to fund.'),
    bi('NSCC variation margin and liquidity.', 'NSCC variation margin and liquidity.'),
    bi('Adjusted SOFR−EFFR; direct VM or liquidity responses; IM calls are a related proxy only.', 'Adjusted SOFR−EFFR; direct VM or liquidity responses; IM calls are a related proxy only.'), 'NSCC_VM_LIQUIDITY')
add('ECS-NSCC-03', ['ECS-NSCC-02A'],
    bi('Equity-market trading volume surges.', 'Equity-market trading volume surges.'),
    bi('Higher delivery demand and securities-availability pressures may leave more positions undelivered.', 'Higher delivery demand and securities-availability pressures may leave more positions undelivered.'),
    bi('NSCC CNS settlement and outstanding fails.', 'NSCC CNS settlement and outstanding fails.'),
    bi('Cboe volume; SEC CNS outstanding FTD balances, not a fail rate.', 'Cboe volume; SEC CNS outstanding FTD balances, not a fail rate.'))
add('ECS-SET-01', ['ECS-NSCC-04', 'ECS-DTC-01'],
    bi('A shorter settlement cycle or longer trading hours, such as T+1, T+0, or 24x5.', 'A shorter settlement cycle or longer trading hours, such as T+1, T+0, or 24x5.'),
    bi('Changed processing, affirmation, and funding windows may make late or manual steps bottlenecks; any increase in fails requires evidence.', 'Changed processing, affirmation, and funding windows may make late or manual steps bottlenecks; any increase in fails requires evidence.'),
    bi('NSCC and DTC settlement; retain separate CNS and non-CNS outcomes.', 'NSCC and DTC settlement; retain separate CNS and non-CNS outcomes.'),
    bi('Official implementation milestones; two distinct continuous monthly fail-rate series.', 'Official implementation milestones; two distinct continuous monthly fail-rate series.'))
add('ECS-NSCC-06', ['ECS-NSCC-03A'],
    bi('An NSCC clearing member actually defaults or NSCC ceases to act for it.', 'An NSCC clearing member actually defaults or NSCC ceases to act for it.'),
    bi("NSCC closes out the member's open CNS long and short positions, facing market-price risk during buy-ins and liquidation.", "NSCC closes out the member's open CNS long and short positions, facing market-price risk during buy-ins and liquidation."),
    bi('NSCC CNS close-out after ceasing to act.', 'NSCC CNS close-out after ceasing to act.'),
    bi('Direct evidence of named-member default, cease-to-act action, and CNS close-out.', 'Direct evidence of named-member default, cease-to-act action, and CNS close-out.'))
add('ECS-DTC-02', ['ECS-DTC-04'],
    bi('A DTC settling bank has a funding, credit, or operational problem.', 'A DTC settling bank has a funding, credit, or operational problem.'),
    bi('If the bank refuses or fails to settle its aggregate net-net balance over Fedwire, end-of-day money settlement cannot complete on time for the participants it represents.', 'If the bank refuses or fails to settle its aggregate net-net balance over Fedwire, end-of-day money settlement cannot complete on time for the participants it represents.'),
    bi('DTC settling-bank money settlement.', 'DTC settling-bank money settlement.'),
    bi('Named settling-bank and Fedwire notices; the CP-minus-bill spread is context only.', 'Named settling-bank and Fedwire notices; the CP-minus-bill spread is context only.'))
add('ECS-DTC-05', ['ECS-DTC-02A'],
    bi('A large DTC participant suffers a cyber event or major system outage.', 'A large DTC participant suffers a cyber event or major system outage.'),
    bi('Impaired participant connectivity or instruction transmission disrupts book-entry transfers and settlement, potentially invoking participant-system-disruption handling.', 'Impaired participant connectivity or instruction transmission disrupts book-entry transfers and settlement, potentially invoking participant-system-disruption handling.'),
    bi('DTC participant system disruption and affected instructions.', 'DTC participant system disruption and affected instructions.'),
    bi('Named-participant incidents, applicable software, and DTC service evidence; KEV counts are leads only.', 'Named-participant incidents, applicable software, and DTC service evidence; KEV counts are leads only.'))
add('TEAM-ECS-01', ['ECS-NSCC-01A'],
    bi('A sharp equity selloff or large price swings.', 'A sharp equity selloff or large price swings.'),
    bi('Reassessment of position risk may change Clearing Fund requirements and generate additional margin calls.', 'Reassessment of position risk may change Clearing Fund requirements and generate additional margin calls.'),
    bi('NSCC Clearing Fund calls, distinct from daily VM payments.', 'NSCC Clearing Fund calls, distinct from daily VM payments.'),
    bi('VIX; margin calls divided by prior-quarter IM.', 'VIX; margin calls divided by prior-quarter IM.'))
add('TEAM-ECS-02', ['ECS-NSCC-01C'],
    bi('Equity-market moves exceed the margin model\'s expected coverage.', 'Equity-market moves exceed the margin model\'s expected coverage.'),
    bi('Losses on some historical positions exceed model-required margin, producing backtesting breaches that indicate coverage gaps.', 'Losses on some historical positions exceed model-required margin, producing backtesting breaches that indicate coverage gaps.'),
    bi('NSCC margin-model coverage and backtesting.', 'NSCC margin-model coverage and backtesting.'),
    bi('VIX; backtesting breach counts; retain the overlapping trailing-12-month definition.', 'VIX; backtesting breach counts; retain the overlapping trailing-12-month definition.'))
add('TEAM-ECS-03', ['ECS-NSCC-02B'],
    bi('Equity trading volume surges.', 'Equity trading volume surges.'),
    bi('If trade-capture and netting loads approach actual capacity, delays or outages may occur; separate operational evidence is required.', 'If trade-capture and netting loads approach actual capacity, delays or outages may occur; separate operational evidence is required.'),
    bi('NSCC trade-capture and netting systems.', 'NSCC trade-capture and netting systems.'),
    bi('Reuse Cboe volume; obtain separate NSCC-specific latency or outage data.', 'Reuse Cboe volume; obtain separate NSCC-specific latency or outage data.'))
add('TEAM-ECS-04', ['ECS-NSCC-03A'],
    bi('A named broker or bank member deteriorates in credit without a confirmed default.', 'A named broker or bank member deteriorates in credit without a confirmed default.'),
    bi('Higher credit risk may prompt surveillance or risk measures; CNS close-out following actual default routes to NSCC-06.', 'Higher credit risk may prompt surveillance or risk measures; CNS close-out following actual default routes to NSCC-06.'),
    bi('NSCC member credit surveillance and risk measures.', 'NSCC member credit surveillance and risk measures.'),
    bi('Named-member ratings and risk actions; Baa spreads provide context only.', 'Named-member ratings and risk actions; Baa spreads provide context only.'))
add('TEAM-ECS-05', ['ECS-NSCC-05'],
    bi('Known peaks such as triple witching, Russell reconstitution, or S&P index rebalances.', 'Known peaks such as triple witching, Russell reconstitution, or S&P index rebalances.'),
    bi('Activity bunches on predictable dates, raising processing load; additional fails or outages require separate validation.', 'Activity bunches on predictable dates, raising processing load; additional fails or outages require separate validation.'),
    bi('NSCC peak-date processing and subsequent settlement.', 'NSCC peak-date processing and subsequent settlement.'),
    bi('Authoritative event calendars; reuse volume and FTD; distinct from supplemental liquidity deposits.', 'Authoritative event calendars; reuse volume and FTD; distinct from supplemental liquidity deposits.'))
add('TEAM-ECS-06', ['ECS-DTC-02B'],
    bi('A cloud, network, or shared vendor has a widespread outage.', 'A cloud, network, or shared vendor has a widespread outage.'),
    bi('Transmission requires a verified DTC or participant dependency and evidence that relevant connections or instructions were impaired.', 'Transmission requires a verified DTC or participant dependency and evidence that relevant connections or instructions were impaired.'),
    bi('DTC service dependencies and instructions; link participant disruptions to DTC-05 without duplication.', 'DTC service dependencies and instructions; link participant disruptions to DTC-05 without duplication.'),
    bi('Vendor incident histories and durations, dependencies, and direct DTC notices.', 'Vendor incident histories and durations, dependencies, and direct DTC notices.'))
add('TEAM-ECS-07', ['ECS-DTC-03'],
    bi('IPO or bond issuance rises sharply.', 'IPO or bond issuance rises sharply.'),
    bi('More issues increase eligibility-review and initial-settlement demand; backlogs depend on capacity and observed processing.', 'More issues increase eligibility-review and initial-settlement demand; backlogs depend on capacity and observed processing.'),
    bi('DTC new-issue eligibility and initial settlement; provisionally classified under ECS.', 'DTC new-issue eligibility and initial settlement; provisionally classified under ECS.'),
    bi('Market-wide 424B counts; monthly DTC issuance counts and processing delays.', 'Market-wide 424B counts; monthly DTC issuance counts and processing delays.'))

add('TEAM-ECS-08', ['ECS-DTC-02A'],
    bi('A cyberattack or major outage directly affects relevant DTC systems.', 'A cyberattack or major outage directly affects relevant DTC systems.'),
    bi('If DTC instruction intake, processing, or connectivity is unavailable, affected participants may experience delayed book-entry transfers and settlement.', 'If DTC instruction intake, processing, or connectivity is unavailable, affected participants may experience delayed book-entry transfers and settlement.'),
    bi('DTC service continuity, distinct from participant system disruption under DTC-05.', 'DTC service continuity, distinct from participant system disruption under DTC-05.'),
    bi('Direct DTC service and restoration notices; sector vulnerability counts alone are insufficient.', 'Direct DTC service and restoration notices; sector vulnerability counts alone are insufficient.'))

MAPPINGS = []
def mapping(old, new, action_cn, action_en, transfer):
    MAPPINGS.append(dict(legacy_id=old, revised_ids=new, action=bi(action_cn,action_en), validation_transfer=transfer))

mapping('FICC-GSD-01',['FICC-GSD-01'],'Similar; converged to margin per the example; original test kept.','Aligned to margin requirements; retain the original test.','same_specification')
mapping('FICC-GSD-02',['FICC-GSD-02'],'Similar; written as settlement liquidity per the example; spread results are only an indirect proxy.','Aligned to settlement liquidity; the spread result remains an indirect proxy.','proxy_only')
mapping('FICC-GSD-03',['FICC-GSD-03'],'Similar; access and Sponsored kept; removed the claim that exposure necessarily concentrates in a few sponsoring members.','Aligned to onboarding and Sponsored activity; remove inevitable sponsor-concentration claims.','descriptive_only')
mapping('FICC-GSD-04',['FICC-GSD-04','FICC-GSD-06'],'Split into credit deterioration and actual default per the example; a downgrade is no longer written directly as a mutualized loss.','Split credit deterioration from actual default; a downgrade does not directly imply mutualized losses.','split_event_stages')
mapping('FICC-MBSD-01',['FICC-MBSD-01'],'Similar; TBA price to margin kept per the example; proxy and test limits kept.','Aligned to TBA prices and margin; retain proxy and test limitations.','same_specification')
mapping('FICC-GSD-05',['TEAM-FICC-01'],'Different, non-conflicting mechanism; competition chain kept; the new GSD-05 refers specifically to GCF performance.','Retain competition as a separate extension; reference GSD-05 concerns GCF obligations.','unrun_outcome')
mapping('FICC-GSD-06',['FICC-GSD-08','TEAM-FICC-02'],'Clearing-bank branch follows example GSD-08; member or vendor branch kept separately. The old ID is given to actual default.','Align the clearing-bank branch to GSD-08; retain member/vendor operations separately. Reference GSD-06 means actual default.','split_actor_roles')
mapping('FICC-MBSD-02',['TEAM-FICC-03'],'GSE reform kept; example MBSD-02 is pool delivery failure and cannot replace it under the same ID.','Retain GSE reform; reference MBSD-02 concerns pool-delivery fails, a different mechanism.','unrun_outcome')
mapping('ECS-NSCC-01A',['TEAM-ECS-01'],'IM Margin calls and VM are different processes; no conflict; kept separately.','Retain IM calls separately because they differ from VM payments.','same_specification')
mapping('ECS-NSCC-01B',['ECS-NSCC-01'],'Same as the example equity volatility to VM; adopts its ID and process.','Align equity volatility to VM using the reference ID and process.','same_specification')
mapping('ECS-NSCC-01C',['TEAM-ECS-02'],'Backtesting coverage is a different process and is kept; a breach is not equated with an actual loss.','Retain backtesting coverage separately; breaches do not establish realized loss.','same_specification')
mapping('ECS-NSCC-02A',['ECS-NSCC-03'],'Similar to the example volume to CNS fails; ID changed; FTD is still an undelivered balance.','Align volume to CNS fails and renumber; FTD remains an outstanding balance.','same_specification')
mapping('ECS-NSCC-02B',['TEAM-ECS-03'],'System capacity differs from delivery failure; no conflict; capacity chain kept.','Retain capacity separately from settlement fails.','unrun_outcome')
mapping('ECS-NSCC-03A',['TEAM-ECS-04','ECS-NSCC-06'],'Pre-default credit chain kept; actual default follows the example CNS close-out chain.','Retain pre-default credit risk; align actual default to the reference CNS close-out chain.','split_event_stages')
mapping('ECS-NSCC-03B',['ECS-NSCC-02'],'Targets VM and liquidity per the example; passing the old IM ratio does not mean the new target has passed.','Align to VM and liquidity; a legacy IM-ratio pass does not validate the revised target.','target_changed')
mapping('ECS-NSCC-04',['ECS-SET-01'],'Merged with the old DTC-01 into one event chain; NSCC results kept separately; no assumption that fails increase.','Merge the shared event with legacy DTC-01, retaining a separate NSCC outcome; do not presume rising fails.','merged_separate_outcomes')
mapping('ECS-NSCC-05',['TEAM-ECS-05'],'Known peak days are not the example supplemental liquidity deposit; no conflict; kept and renumbered.','Retain known peak dates separately from the reference supplemental-liquidity-deposit mechanism.','unrun_outcome')
mapping('ECS-DTC-01',['ECS-SET-01'],'Merged into a shared regime-event chain, but DTC non-CNS results are not mixed with NSCC.','Merge the rule-change event while retaining the separate DTC non-CNS outcome.','merged_separate_outcomes')
mapping('ECS-DTC-02A',['ECS-DTC-05','TEAM-ECS-08'],'Participant branch follows example DTC-05; DTC own-system branch kept separately. A KEV listing does not prove exposure.','Align the participant branch to DTC-05 and retain DTC-owned system disruption separately. KEV additions do not establish exposure.','split_actor_roles')
mapping('ECS-DTC-02B',['TEAM-ECS-06'],'Vendor root cause does not conflict and is kept; if it maps to the same participant outage, the event is linked only once.','Retain vendor causes; link once when they lead to the same participant disruption.','unrun_outcome')
mapping('ECS-DTC-03',['TEAM-ECS-07'],'New-issue processing differs from the example market disruption; no conflict; kept and renumbered.','Retain new-issue processing separately from market disruption and renumber.','unrun_outcome')
mapping('ECS-DTC-04',['ECS-DTC-02'],'Rewritten as the settlement-bank payment chain; removed the assertion that DTC must cover the shortfall; the bank role must be established first.','Align to settling-bank payments; remove automatic DTC gap-funding claims and verify the bank role first.','scope_changed')

INTRO = {
 'CN': [
  'This version aligns the existing FICC and ECS transmission chains with the three-step examples provided by DTCC: similar chains adopt the example mechanism, conflicting wording follows the example, and independent non-conflicting mechanisms are kept as team extensions. All 22 original chains remain traceable; none were deleted for failing a test.',
  'After revision there are 25 routes: 14 keep the example IDs and 11 use TEAM IDs. Two regime-change chains were merged and four broad hypotheses were split by event stage or institutional role. A TEAM ID marks a team extension and does not mean DTCC has confirmed the hypothesis.',
  'The body of each chain only answers the external event, the transmission mechanism and the specific process. Market indicators are monitoring leads and test results are a separate evidence layer; neither directly proves that a news item has caused a business loss.',
  'The framework still uses the product of external shock S and internal vulnerability V, with no E added. Business relevance is confirmed when a chain is matched; missing V stays missing. This document was revised on October 21, 2026; statistical evidence carries over from the October 16 snapshot, with no new collection or model reruns.',
 ],
 'EN': [
  'The 22 original FICC and ECS entries are aligned with the supplied DTCC examples. Similar chains follow the reference, conflicts defer to it, and distinct mechanisms without conflicts remain. All original entries are mapped, including failed or incomplete tests.',
  'The 25 revised routes comprise 14 reference IDs and 11 TEAM extensions. Two rule-change entries are merged, and four broader hypotheses are split by event stage or institutional role. TEAM identifies a project extension, not a DTCC-confirmed hypothesis.',
  'Each row states the world event, mechanism, and specific process. Indicators and historical tests provide separate evidence; they do not establish event-specific business loss.',
  'Risk priority remains external shock S multiplied by internal vulnerability V, without E. Check relevance at chain matching and preserve missing V. Definitions were revised on October 21, 2026; evidence remains the October 16 snapshot. No new collection or model run was performed.',
 ]
}

GUIDANCE = {
 'CN': [
  ('Shown together as one process', 'ECS-NSCC-01 and ECS-NSCC-02 are placed on the same NSCC variation margin and liquidity card per the example, keeping both the price and funding routes. The original IM margin-call and backtesting chains stay separate and are not merged with VM into one indicator.'),
  ('The same ID does not mean the same mechanism', 'The new GSD-05 is GCF performance, the new GSD-06 is actual default, the new MBSD-02 is pool delivery, the new NSCC-04 is concentrated positions, the new NSCC-05 is the supplemental liquidity deposit, the new DTC-01 is MMI acknowledgement, the new DTC-03 is market disruption and the new DTC-04 is the Canadian link. Old results can only be linked through the mapping table below, never directly by ID.'),
  ('Non-conflicting extensions are kept', 'Competition, GSE reform, member operations, IM margin calls, backtesting coverage, capacity, pre-default credit, peak days, vendors, new issuance and DTC own-system outages are all kept. A more specific example does not automatically rule out these different mechanisms.'),
 ],
 'EN': [
  ('Display by process', 'Following the reference, ECS-NSCC-01 and ECS-NSCC-02 share one NSCC variation-margin and liquidity card, with separate price and funding routes. IM calls and backtesting remain separate processes rather than interchangeable VM measures.'),
  ('Matching IDs do not imply matching mechanisms', 'Reference GSD-05 is GCF obligations, GSD-06 actual default, MBSD-02 pool delivery, NSCC-04 concentrated positions, NSCC-05 supplemental liquidity deposits, DTC-01 MMI acknowledgment, DTC-03 market disruption, and DTC-04 the Canadian link. Map legacy evidence explicitly rather than joining on ID alone.'),
  ('Retain distinct extensions', 'Competition, GSE reform, member operations, IM calls, backtesting, capacity, pre-default credit, peak dates, vendors, new issuance, and DTC-owned system disruption remain in scope. A more specific reference example does not invalidate a different mechanism.'),
 ]
}

VALIDATION = {
 'CN': [
  ('FTD Results can be kept but not over-interpreted', 'The old NSCC-02A maps to the new NSCC-03: high-volume weeks are associated with 30.4 million more undelivered shares, HAC p=1.3e-05, n=413 weeks. The old card threshold was passed; this does not prove an increase in failure flow, failure rate, insufficient system capacity or a DTCC loss.'),
  ('The funding chain does not carry over the old pass label', 'For the old NSCC-03B, the IM margin-call ratio in the same quarter ρ=0.454, 95% interval [0.197, 0.680], n=23, old card threshold passed; change ρ=0.154, later period ρ=0.086, BH q=0.119. The new NSCC-02 focuses on VM and liquidity, so the old result is only related evidence. The next-quarter VM ratio of about 0.711 is an exploration with a changed outcome and lag and cannot be treated as the new chain passing.'),
  ('Remaining full statistics kept', 'GSD-01:ρ=0.408, interval crosses zero; GSD-02: coefficient 0.021bp, p=0.976; MBSD-01:ρ=0.150, interval crosses zero. For the old NSCC-01A, 01B and 01C, the same-quarter ρ are 0.195, 0.081 and 0.414 respectively, all with intervals crossing zero. The original eight fully executed tests and two old card thresholds passed remain conclusions of the old specification only.'),
  ('Cases assigned by stage and institution', 'The Lehman material is kept as a default-management case; it does not prove that any downgraded member has defaulted, nor that surviving members suffered mutualized losses. The split GSD-06 and NSCC-06 still need checks of the specific loss-allocation or CNS close-out steps. The market effects of ICBC and the effect on BNY cannot automatically become a GSD or DTC service outage.'),
  ('Regime events take results separately', 'The new SET-01 shares the implementation date, but NSCC CNS and DTC non-CNS fail rates are analyzed separately. A continuous history for three months before and after is still missing and cannot be replaced by two snapshots; the first-day data also does not support a necessary increase.'),
 ],
 'EN': [
  ('Retain the FTD result within its scope', 'Legacy NSCC-02A maps to revised NSCC-03: high-volume weeks were associated with 30.4 million more outstanding FTD shares, HAC p=1.3e-05, n=413 weeks. It met the legacy card threshold. This does not establish new fail flows, a fail rate, inadequate system capacity, or DTCC loss.'),
  ('Do not transfer the funding pass label', 'The legacy NSCC-03B IM-call ratio had same-quarter ρ=0.454, 95% interval [0.197, 0.680], n=23, meeting its legacy card threshold. Correlation in changes was 0.154, later-period correlation 0.086, and BH q=0.119. Revised NSCC-02 concerns VM and liquidity, so the old result is related evidence only. The approximately 0.711 next-quarter VM result changed both outcome and lag and remains exploratory.'),
  ('Preserve the other complete tests', 'GSD-01: ρ=0.408 with an interval crossing zero; GSD-02: coefficient 0.021 bp and p=0.976; MBSD-01: ρ=0.150 with an interval crossing zero. Legacy NSCC-01A, 01B, and 01C had same-quarter ρ of 0.195, 0.081, and 0.414, all with intervals crossing zero. Eight completed statistical tests and two card-threshold passes remain conclusions about the legacy specifications only.'),
  ('Assign cases by stage and actor', 'Retain Lehman materials as default-management evidence. They do not establish that a downgraded member has defaulted or that surviving members suffered mutualized losses. The split GSD-06 and NSCC-06 routes still require evidence for the specific loss-allocation or CNS close-out step. Treasury-market and BNY effects from the ICBC incident do not automatically establish a GSD or DTC service disruption.'),
  ('Separate rule-change outcomes', 'Revised SET-01 shares the implementation event but analyzes NSCC CNS and DTC non-CNS fail rates separately. Continuous history for the specified three months before and after is still missing; two snapshots are not a substitute. First-day evidence also does not support an inevitable increase.'),
 ]
}

DATA_GUIDANCE = {
 'CN': [
  ('Collect once, share', 'Each news item, event, market series and PQD cell is stored once and linked by chain ID. Cboe volume is reused for CNS, capacity and peak days; SEC FTD is reused for CNS and peak days; funding and credit series are shared across the relevant business lines.'),
  ('Indicators do not prove business reach', 'Optional monitoring indicators for each chain are in the accompanying structured list. For member credit, bank, cyber and vendor events, the named institution, its role, dependencies and direct process evidence must be checked. A KEV listing, an industry credit spread or a market-wide outage cannot replace this information.'),
  ('V Keep the prior-period publicly available definition', 'Margin routes can study the stress shortfall relative to IM, payment routes can study payment obligations relative to qualifying liquid resources, and member routes can study concentration. PQD 4.4.3 is stress loss in excess of IM, not total loss; the indicator publication date must precede the assessment date.'),
  ('V and missing values', 'Shared systems 17.2/17.3 cannot be treated as standalone NSCC or GSD capacity; where DTC lacks a matching vulnerability, it stays missing, is not filled with 0, and the external shock alone cannot be labelled a complete risk score.'),
 ],
 'EN': [
  ('Collect shared inputs once', 'Store each document, event, market series, and PQD cell once and link it to chain IDs. Reuse Cboe volume across CNS, capacity, and peak-date routes; reuse SEC FTD across CNS and peak dates; share funding and credit series across relevant businesses.'),
  ('Indicators are not proof of process impact', 'Optional monitoring indicators are listed in the accompanying structured catalog. Member-credit, bank, cyber, and vendor events require a named entity, its role, relevant dependencies, and direct process evidence. KEV additions, broad credit spreads, and market-wide outages are not substitutes.'),
  ('Use previously published V', 'Margin routes may examine stress shortfalls relative to IM; payment routes may examine obligations relative to qualifying liquid resources; member routes may examine concentration. PQD 4.4.3 is stress loss exceeding IM, not gross loss. Publication dates must precede the assessment time.'),
  ('Preserve missing vulnerability', 'Shared-system fields 17.2/17.3 are not independent NSCC or GSD capacity measures. Missing DTC vulnerability stays missing rather than zero. A shock-only indicator is not a complete risk score.'),
 ]
}
