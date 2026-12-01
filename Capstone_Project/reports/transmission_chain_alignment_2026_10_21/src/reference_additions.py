"""Chinese translations of the 31 reference chains not present in v2.

Each tuple is world event, mechanism, process touched, and optional indicator.
English is copied directly from the supplied reference, not regenerated here.
"""
TRANSLATIONS = {
 'ECS-NSCC-04': (
  'A member holds large concentrated positions.',
  'The member capital or liquidity is under strain.',
  'NSCC raises the requirements for that member.', ''),
 'FICC-MBSD-02': (
  'Problems in mortgage pool supply or reference data, for example pool allocation or data errors around month-end settlement.',
  'Members cannot meet pool delivery obligations on time, causing fails; FICC charges a fail fee on the funds amount of each failed position.',
  'MBSD Pool settlement and fail charges.',
  'SIFMA Monthly settlement cycle; share of pool delivery obligations not met on time.'),
 'FICC-MBSD-03': (
  'A clearing member faces financial stress, such as a downgrade, negative news or deteriorating results.',
  'Once a member is placed on the watch list, FICC can require clearing fund deposits above the Rule 4 amount; the member must meet every margin call regardless of size.',
  'MBSD Watch-list monitoring and clearing fund requirements.',
  'Credit ratings and outlooks of named members; negative news.'),
 'FICC-GSD-05': (
  'Intraday collateral or funding markets tighten, for example tri-party repo or general collateral funding stress.',
  'A netting member fails to meet its GCF repo collateral allocation or cash obligation by the deadline; its net position is treated as failed to settle, and it pays late fees and interest.',
  'GSD GCF Repo collateral allocation and funds settlement.',
  'SOFR and general collateral repo rates; deadlines related to GCF repo late fees.'),
 'FICC-GSD-07': (
  'Cash investors such as money market funds and corporates reduce repo funding.',
  'CCIT Tri-party repo volume and the netting-member counterparties facing these cash providers contract, pushing funds into or out of the GCF repo service.',
  'GSD CCIT Tri-party repo service and GCF repo.',
  'Money market fund repo allocations; OFR tri-party repo volume.'),
 'FICC-MBSD-04': (
  'Market-wide disruption, such as an exchange trading halt, bank holiday or declared emergency.',
  'FICC Market-disruption or force-majeure powers are invoked to suspend, extend or adjust settlement deadlines and obligations.',
  'MBSD settlement deadlines under market disruption.',
  'Exchange closure or trading-halt announcements; emergency orders.'),
 'FICC-MBSD-05': (
  'A large member system suffers a cyber event or major outage.',
  'The member connection to DTCC systems is impaired, submissions and deliveries are disrupted, and FICC can act under the participant system disruption rule.',
  'MBSD Participant system disruption.',
  'CISA Industry cybersecurity advisories; member outage disclosures.'),
 'FICC-GSD-09': (
  'Futures and Treasury markets move sharply at the same time.',
  'Under the cross-margining arrangement, hedge positions at the affiliated futures clearing organization change the member net risk, so the required GSD fund deposit changes with the portfolio.',
  'GSD Cross-margining and required fund deposits.',
  'Treasury futures volatility; CME and FICC cross-margining program notices.'),
 'FICC-GSD-10': (
  'Heavy issuance in a Treasury auction cycle, or problems settling auctions.',
  'Auction purchases eligible for netting enter net processing and must settle on the issue date, concentrating delivery and funding obligations on that day.',
  'GSD Net processing and settlement of auction purchases.',
  'Treasury auction calendar and size; auction tails and bid-to-cover ratios.'),
 'FICC-MBSD-06': (
  'A large forward pipeline builds up, for example many TBA origination trades agreed to settle in future months.',
  'Forward net settlement positions keep building and are margined before settlement, so later rate moves can swing margin and settlement needs on a large forward book.',
  'MBSD TBA Net processing and forward settlement positions.',
  'TBA Issuance and forward pipeline; mortgage origination volume.'),
 'FICC-MBSD-07': (
  'Rate moves near option expiry move many MBS options into or out of the money.',
  'At expiry or exercise, members must submit cancellations and resulting trades; open option contracts keep generating required fund deposits until settlement.',
  'MBSD Option expiry and exercise.',
  'MBS Option open interest and expiry calendar; rate moves close to expiry.'),
 'FICC-MBSD-08': (
  'Pool allocation details sent through the pool notification service are late or wrong.',
  'EPN Messages miss the T2 timestamp requirement for good delivery or contain inaccurate pool data, so counterparties cannot confirm allocations in time, disrupting subsequent pool settlement.',
  'MBSD Electronic Pool Notification EPN messages and good delivery.',
  'EPN message volume close to the SIFMA notification deadline; reported message errors or discrepancies.'),
 'FICC-MBSD-09': (
  'Cyber threats target the pool notification channel or its users.',
  'EPN Users must maintain cybersecurity programs and attestations; a cyber event can prevent message submission or receipt, and FICC can reject non-compliant messages.',
  'MBSD EPN Cybersecurity and message eligibility.',
  'CISA or FS-ISAC financial-sector cyber advisories; EPN user outage or breach disclosures.'),
 'ECS-NSCC-05': (
  'Large intraday payments or liquidity stress in equity markets.',
  'NSCC Same-day liquidity needs rise, and supplemental liquidity deposits can be called from the members and affiliated families with the largest liquidity exposure.',
  'NSCC Supplemental liquidity deposits.',
  'Equity market volatility close to expiry or roll dates; large liquidity exposure at a single member.'),
 'ECS-NSCC-07': (
  'A settlement bank has operational or credit problems.',
  'The settlement bank refuses or fails to pay the member final net amount over Fedwire, so the member NSCC funds settlement cannot complete on time.',
  'NSCC Settlement bank funds settlement.',
  'Settlement bank credit or outage news; Fedwire disruption notices.'),
 'ECS-NSCC-08': (
  'A retail broker fails or exits suddenly.',
  'Many client accounts must move within set deadlines through the ACATS automated customer account transfer service, concentrating account transfer and settlement activity.',
  'NSCC ACATS Customer account transfers.',
  'Broker failures or FINRA actions; ACATS transfer volume.'),
 'ECS-NSCC-09': (
  'Securities financing markets such as repo or securities lending come under stress.',
  'SFT Novated securities financing transactions in the clearing service are repriced and re-margined, so collateral and settlement obligations on member SFT books swing sharply.',
  'NSCC Securities financing transaction SFT clearing service.',
  'Repo and securities lending spreads; SFT clearing volume.'),
 'ECS-DTC-01': (
  'A money market instrument issuer or its issuing and paying agent has funding problems.',
  'The issuing and paying agent cannot confirm funding for MMI payments presented that day, so MMI maturities and issuance settlement under that issuer acronym are blocked.',
  'DTC MMI Settlement and funding acknowledgement.',
  'Commercial paper and MMI short-term funding stress; issuer or issuing and paying agent credit news.'),
 'ECS-DTC-03': (
  'Market-wide disruption, such as an exchange closure, bank holiday or declared emergency.',
  'DTC Market-disruption or force-majeure powers are invoked to suspend, extend or modify DTC settlement obligations and deadlines.',
  'DTC settlement deadlines under market disruption.',
  'Exchange closure or trading-halt announcements; emergency orders.'),
 'AssetSvc-DTC-01': (
  'A regulator suspends trading in a security, or fraud is found in the security.',
  'DTC A deposit chill or global lock is imposed on the security, restricting deposit or book-entry transfer services for all participants.',
  'DTC Deposit chill and global lock.',
  'FINRA Halts and SEC trading suspensions; court orders for specific securities.'),
 'AssetSvc-DTC-02': (
  'An issuer or transfer agent has transfer or registration problems.',
  'DTC can refuse to credit deposits of a security until its registration in the DTC nominee name is confirmed, affecting its custody and asset services.',
  'DTC Custody, deposit and transfer services.',
  'Transfer agent issues; issuer registration or reorganization events.'),
 'FICC-GSD-11': (
  'Buy-side clients of executing firms, such as hedge funds, come under stress or fail.',
  'The agent clearing member submitting client trades remains responsible to FICC for those trades, so the stress concentrates on that agent member.',
  'GSD Agent clearing service.',
  'Hedge fund and leveraged investor stress; agent clearing Treasury volume.'),
 'ECS-NSCC-10': (
  'Physical processing or back-office operations are disrupted, for example an incident at an operating site.',
  'ESS Backlogs in deliveries, money-only charges and dividend and interest claims in the envelope settlement service delay the related funds settlement.',
  'NSCC Envelope Settlement Service ESS.',
  'Operating-site disruption notices; ESS envelope and claim counts.'),
 'WIS-NSCC-01': (
  'Insurance or retirement-services members come under stress.',
  'Insurance and Retirement Solutions I&RS data and related member-to-member payments are disrupted, affecting settlement flows for annuities, life insurance and retirement products.',
  'NSCC Insurance and retirement solutions settlement.',
  'Insurer credit stress; I&RS payment volume.'),
 'ECS-DTC-04': (
  'Disruption in the Canadian market or the CDS link.',
  'DTC Cross-border trades through the Canadian link in the CDS interface cannot settle normally, blocking cross-border delivery and settlement.',
  'DTC Canadian link cross-border settlement.',
  'Canadian market stress; CDS link status and cross-border volume.'),
 'AssetSvc-DTC-03': (
  'A derivatives clearing organization or futures broker comes under stress.',
  'Pledgee or pledgor instructions in segregated swap margin accounts are disrupted, affecting the collateral held in those accounts.',
  'DTC Segregated swap margin accounts.',
  'Futures or swaps CCP and FCM stress; segregated swap margin balances.'),
 'AssetSvc-DTC-04': (
  'A futures commission merchant FCM holding customer property fails or comes under stress.',
  'Customer property accounts segregated under CFTC rules must be transferred or protected, concentrating the related custody operations.',
  'DTC Customer property segregated accounts.',
  'FCM failure or CFTC action; customer property segregated balances.'),
 'WIS-NSCC-02': (
  'Mutual funds come under stress or face a run, such as large redemptions, pricing or NAV problems.',
  'Fund/SERV Subscription and redemption orders and the related funds settlement between funds and distributors surge or are disrupted, straining the automated settlement process.',
  'NSCC Fund/SERV Mutual fund orders and settlement.',
  'Mutual fund flows and large redemptions; Fund/SERV order and settlement volume.'),
 'WIS-NSCC-03': (
  'Private markets or alternative investments come under stress, for example valuation, liquidity or fund administrator problems.',
  'Alternative Investment Product AIP data and member-to-member AIP payments are disrupted, affecting private-market settlement and reporting.',
  'NSCC Alternative Investment Product AIP service.',
  'Private-market and alternative investment stress; AIP data and payment volume.'),
 'ECS-DTC-06': (
  'Prices move sharply intraday, or participant liquidity is tight.',
  'The receiving participant intraday net debit nears its net debit cap, or the collateral monitor shows a shortfall, so DTC blocks delivery-versus-payment book-entry transfers until collateral or funds are restored.',
  'DTC Risk management controls, including the net debit cap and collateral monitor.',
  'Intraday equity or fixed income volatility; participant funding stress.'),
 'ECS-NSCC-12': (
  'A foreign financial institution linked to NSCC comes under stress, or its market is disrupted.',
  'Under the international link arrangement, cross-border link trades between that foreign participant and NSCC members cannot clear or settle normally.',
  'NSCC International link.',
  'Foreign market or financial institution stress; cross-border link trade volume.'),
}
