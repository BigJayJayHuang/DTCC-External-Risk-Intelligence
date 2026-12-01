# Public news source list

Verified on: 2026-09-25. The mapping between sources and business lines is a research suggestion based on the project slides; individual articles still need human judgment.
This round prefers first-hand announcements from the publishing institutions, so the original text, publication time and updates can be checked. Public website access and the organization White classification are separate questions.

## Five official sources connected

| Source and official feed description | News to watch | Suggested project areas | Method in this prototype |
|---|---|---|---|
| [Federal Reserve](https://www.federalreserve.gov/feeds/feeds.htm) | Monetary policy, bank supervision and liquidity announcements | FICC, macro and market environment; other lines depending on the event | Official news RSS |
| [SEC](https://www.sec.gov/about/rss-feeds) | Securities regulation, market structure, clearing and disclosure announcements | FICC, ECS, ITP, DAS, depending on the event | Official news RSS; not a complete rule library |
| [CFTC](https://www.cftc.gov/RSS/index.htm) | Derivatives regulation, clearing and reporting-rule news | RDS, derivatives markets and cross-business regulatory change | Official general news RSS |
| [ECB](https://www.ecb.europa.eu/home/html/rss.en.html) | European monetary policy, speeches and press releases | Global market background, European business environment | Official news/speeches RSS |
| [BIS](https://www.bis.org/rss) | Financial stability, capital and liquidity, financial market infrastructure announcements | Clearing risk, operational resilience, digital-asset research background | Official media releases RSS |

All connected URLs are in `sources.json` and can be run individually with `id` . No login or API key.
The five sources are a candidate pool; not every item is relevant to the project, and they do not cover all ten business lines.

## Suggested next sources

The pages below were verified to exist publicly, but **no automated collection adapter was written or validated in this version**.

| Source | Use in the project | How to obtain next |
|---|---|---|
| [DTCC official news](https://www.dtcc.com/press-releases) | Business background, product and process changes; helps build business knowledge | Investigate the official feed/list structure and terms of use; use public pages only |
| [CME official news](https://www.cmegroup.com/media-room/press-releases.html) | Peer and potential competitor activity, especially Treasury and repo clearing | Verify an available feed or public news interface, then write an adapter |
| [ICE official Treasury clearing announcement example](https://ir.theice.com/press/news-details/2026/ICE-Clear-Credits-Treasury-Clearing-Service-Receives-SEC-Approval-and-is-Now-Operationally-Live/default.aspx) | Peer activity in FICC markets | Verify ongoing updates via the official news page and keep the publisher self-description |
| [FSB press releases](https://www.fsb.org/content_types/press-releases/) | Non-bank finance, private credit, cyber and systemic risk | Verify the feed and filter relevant topics |
| [IMF news](https://www.imf.org/en/news) | Economic impact of macro and geopolitical events and financial stability background | Verify the news page and report metadata; handle later as needed PDF |

The project slides mention news sources such as Risk.net. Commercial news can supplement the official sources, but this prototype does not assume any free full-text interface or subscription license; verify institutional subscriptions and terms of use first.

## Selection and expansion order

Validate the process on FICC topics first: extract candidate items from Fed/SEC/BIS and manually check titles, links and dates.
Then add public business news from DTCC and CME/ICE so that the “external event, business context, peer activity” material is more complete.
If the team prioritizes RDS, regulatory sources in the relevant jurisdictions should be added; the current five feeds are not enough for full monitoring.
Official announcements cover geopolitical and breaking news only partly; a full version needs a separate assessment of licensed news sources.

The next stage should obtain licensed full text for a small number of highly relevant documents and record event time, rule effective time and the reason for the business mapping.
Do not generate severity or causal-chain conclusions from words in the title alone.
