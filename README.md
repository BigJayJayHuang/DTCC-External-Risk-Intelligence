# Risk Horizon — DTCC External Risk Intelligence

**A human-in-the-loop early-warning system that turns public news, market data and prediction markets into weekly, explainable risk cards for DTCC's business lines.**

Risk Horizon screens external information every week, links each signal to a documented *transmission chain* (how an outside event could reach a specific DTCC service), scores it as **Severity = external shock (S) × internal vulnerability (V)**, and publishes the result to a static dashboard only after a person has reviewed it.

| Quick links | |
|---|---|
| Live dashboard | [bigjayjayhuang.github.io/DTCC-External-Risk-Intelligence](https://bigjayjayhuang.github.io/DTCC-External-Risk-Intelligence/) (GitHub Pages, served from [`docs/`](docs/index.html)) |
| Analyst review page | [`docs/review.html`](docs/review.html) — review the week's cards (score, text, chain feedback) and the AI-proposed news before they reach the board |
| Project index | [`Capstone_Project/README.md`](Capstone_Project/README.md) |
| Transmission chain board | [`Capstone_Project/TRANSMISSION_CHAIN_INDEX.md`](Capstone_Project/TRANSMISSION_CHAIN_INDEX.md) |
| Weekly operating runbook | [`Capstone_Project/data/events/WEEKLY_RUNBOOK.md`](Capstone_Project/data/events/WEEKLY_RUNBOOK.md) |
| Dashboard data contract | [`docs/data/README.md`](docs/data/README.md) |
| Complete project download | [Capstone_Project_Complete.zip](https://github.com/BigJayJayHuang/DTCC-External-Risk-Intelligence/releases/download/data-latest/Capstone_Project_Complete.zip) (rebuilt by the daily workflow) |

---

## Contents

1. [Purpose of this document](#1-purpose-of-this-document)
2. [Project overview](#2-project-overview)
3. [Business context and objective](#3-business-context-and-objective)
4. [How the system works](#4-how-the-system-works)
5. [Scope of work](#5-scope-of-work)
6. [Current state](#6-current-state)
7. [Key deliverables](#7-key-deliverables)
8. [Frameworks and standards](#8-frameworks-and-standards)
9. [Data sources](#9-data-sources)
10. [Repository and documentation guide](#10-repository-and-documentation-guide)
11. [Setup and dependencies](#11-setup-and-dependencies)
12. [Paths not taken and alternatives considered](#12-paths-not-taken-and-alternatives-considered)
13. [Recommendations for future work](#13-recommendations-for-future-work)
14. [Limitations and responsible use](#14-limitations-and-responsible-use)

---

## 1. Purpose of this document

This README is the hand-over document for the repository. It explains what the project set out to do, how the pipeline and dashboard work, what is finished and what is not, where every major artifact lives, and how a new team (at DTCC or in a future capstone cohort) can run, verify and extend the work without prior context.

## 2. Project overview

| Item | Detail |
|---|---|
| Project name | Risk Horizon — DTCC External Risk Intelligence |
| Program | Duke University FinTech capstone, in partnership with DTCC |
| Term | Fall 2026 |
| Team | Olivia Cai — Business Analyst (dashboard and risk-card design) · Jason Huang — Software Engineer & Product Manager · Peiyuan Shan — Data Analyst (data collection and processing) |
| Faculty | Prof. John Fimbel (instructor) · Rebeca Hechtman (teaching assistant) |
| Sponsor | The Depository Trust & Clearing Corporation (DTCC) |
| Sponsor contact / Scrum master | David Chu, Director, IT Risk Management, DTCC |
| Summary | A reproducible pipeline and dashboard that detect external events relevant to DTCC's clearing, settlement and adjacent businesses, explain the path by which they could matter, and score them consistently with human review at every publishing step. |

## 3. Business context and objective

**Problem.** DTCC's businesses (FICC, NSCC/DTC under Equity Clearing & Settlement, Repository & Derivatives Services, and others) are exposed to events that start outside the firm: rate and funding shocks, member credit stress, regulatory deadlines, cyber incidents at vendors, market-structure changes. Relevant signals are scattered across thousands of news items, regulatory releases and market series each week. Analysts need a short, defensible list of what changed, why it matters for a specific service, and how worried to be.

**Intended outcome.** A weekly, explainable risk view in which every card:

- is tied to a written transmission chain (event → channel → affected service → observable outcome);
- shows a shock score from public evidence and a vulnerability score from DTCC's public quantitative disclosures (PQD) or a documented public proxy;
- carries a plain-English "So what / So now what", the related news, and — where a liquid market exists — what prediction markets expect;
- is published only after a reviewer approves it.

**Proposed KPIs** (definitions are in place; most need a longer live history to measure reliably):

| KPI | How it is measured |
|---|---|
| Coverage | Share of DTCC's 12 risk families and 10 business lines with at least one monitored card |
| Freshness | Weekly run completed and dashboard updated by Monday after the week closes; daily data job success rate |
| Screening precision | Classifier agreement with the hand-labelled golden set (`Capstone_Project/validation/fixtures/`) |
| Analyst effort | Items reaching human review per week vs. raw items collected |
| Traceability | Share of published cards with source URL, timestamp, prompt version and reviewer recorded (target: 100%) |

## 4. How the system works

```mermaid
flowchart LR
  subgraph Collect["1 · Collect (public data only)"]
    N[News: Google News RSS,<br/>publisher & official feeds]
    M[Markets: FRED, OFR, Cboe,<br/>SEC fails, Freddie Mac]
    D[DTCC disclosures:<br/>PQD, financial statements]
    K[Kalshi prediction<br/>market prices]
  end
  subgraph Process["2 · Screen and score"]
    F[Pre-filter and<br/>deduplicate]
    L[LLM classifier<br/>prompt v1.6 / v1.7]
    S["Shock S (1–5)<br/>indicators + events"]
    V["Vulnerability V (1–5)<br/>PQD or public proxy"]
    X["Severity = S × V<br/>(1–25)"]
  end
  subgraph Review["3 · Human review"]
    R[Review sheet and<br/>admin review page]
  end
  subgraph Publish["4 · Publish"]
    E[export_risk_output.py<br/>+ validate_output.py]
    B[Static dashboard<br/>docs/index.html]
  end
  N --> F --> L --> R
  M --> S
  D --> V
  S --> X
  V --> X
  K --> E
  R --> E
  X --> E --> B
```

### 4.1 Weekly cycle

The weekly run is one command per Monday–Sunday week (`python -m validation.weekly_news_run --week-start <Monday>`, from `Capstone_Project/`). It:

1. **Collects** Google News RSS results for each card's search terms, publisher and official feeds, and the daily official-news export, with publication dates checked against the week window.
2. **Pre-filters and estimates cost** with a dry run; the run stops if the estimate exceeds the budget cap (`--cap`) or an earlier charge is unreconciled.
3. **Classifies** each item with a large language model (AWS Bedrock) using a versioned, frozen prompt. Prompt v1.7 adds forward-looking tags (topic, lean, verbatim quote, subject) used by the market box.
4. **Groups and gates** candidates: drops non-US items, groups duplicates into proposed events, and routes routine market-move news to "context".
5. **Writes a review sheet** (`data/events/review/review_<Monday>.csv`). It never writes the event register directly.
6. **Attaches the market view**: a point-in-time Kalshi snapshot as of the Sunday close of that week, matched to the classifier's forward-looking tags. A Kalshi failure is logged and never stops the week.

A reviewer then approves or rejects proposals (spreadsheet or [`docs/review.html`](docs/review.html)); approved events are promoted to the register, cards are scored, plain-English narratives are drafted and reviewed, and `docs/data/export_risk_output.py` rebuilds the single file the dashboard reads, `docs/data/risk_output.json`. `docs/data/validate_output.py` checks it before it is pushed.

### 4.2 Analyst review page and live board

[`docs/review.html`](docs/review.html) has two tabs behind a sign-in:

- **Cards** — the week's scored cards. The reviewer sees the model's S × V next to their own review (sliders for S and V, risk family), the transmission chain, signal and vulnerability details, and editable *So what / So now what*. Each card is **approved as is**, **approved with edits** (reason code required) or **denied** (reason code or comment required). Right/Wrong marks on each chain step, reason codes and a training checkbox feed a **feedback export for the model** (JSONL), and a *Feedback & learning* view summarises the week.
- **News queue** — the AI-proposed news from the weekly run, approved onto cards or denied; its export is imported by `Capstone_Project/validation/apply_review_decisions.py`.

Decisions are shared through [`docs/live_sync.js`](docs/live_sync.js): they apply instantly in the reviewer's browser and are committed in the background to `docs/data/live_decisions.json` with the reviewer's fine-grained GitHub token, so every viewer's board updates (about a minute on other devices, once GitHub Pages republishes). On the board, an edited card is tagged **Analyst-adjusted**, a denied card is removed, and a signed-in analyst can send any card back to review with **Move to review**. History with undo covers every decision. The weekly scoring run still sets the official score.

The board's business-line tabs show each line's stage: ● live (scored weekly), ◐ chains built (DAS, Asset Services), ○ planned.

### 4.3 Scoring model

| Component | Meaning | Source |
|---|---|---|
| **S** — external shock, 1–5 | How strong this week's external signal is for the card | Market indicators against rolling historical thresholds, plus reviewed events in the register |
| **V** — internal vulnerability, 1–5 | How thin the relevant buffer looked in the latest available quarter | DTCC PQD fields where available (6 cards), otherwise a documented public proxy (10 cards); never simulated in the main ranking |
| **Severity** = S × V, 1–25 | Ranking value | High 15–25, Medium 8–14, Low 1–7; null when S or V is missing |
| Market factor (optional) | Prediction-market adjustment for vetted topics | `clamp(0.75 + 0.5·p, 0.75, 1.25)`; **off by default** (`--apply-market-factor`) and shown as a box, not a score change |

Scoring specifications are written and committed **before** any score is computed (`Capstone_Project/results/scoring/`), protected files are hash-checked by the test suite, and every published number records the spec and prompt version that produced it.

### 4.4 Research foundation

The cards rest on a body of research kept in `Capstone_Project/risk_business_ml/` and `Capstone_Project/reports/`:

- **Transmission chain catalog** — 56 chains (45 DTCC reference chains + 11 team extensions) in a three-step format, consolidated into **16 proposed cards** for the dashboard.
- **Validation of chains** — event-window tests and next-quarter PQD correlation tests with block-bootstrap intervals and Benjamini–Hochberg control; 10 core chains signed off in round 1, 31 newer chains reviewed (none fully validated yet, and this is reported plainly).
- **Shared public-data database** — a SQLite snapshot (~63k records) refreshed daily by GitHub Actions and distributed as a release asset.
- **Gap-only simulation** — conditional scenario models used only for links where no public data exists; observed data is never replaced by generated values.

## 5. Scope of work

**In scope**

- Public, non-confidential data only: news, regulator releases, market series, DTCC public disclosures and public prediction markets.
- FICC (GSD, MBSD) and ECS (NSCC, DTC) as the scored business lines, plus DAS transmission chains; research and data-requirement mapping for all ten DTCC business lines.
- The weekly pipeline, scoring rules, review workflow, dashboard and supporting validation research.

**Out of scope**

- DTCC internal data, member-level exposures or production systems.
- Calibrated loss probabilities, causal claims or automated decisions; scores are screening aids.
- Fully automated publishing without human review.
- Real authentication: the review page's admin sign-in is a demonstration gate only (see §14).

## 6. Current state

| Status | Item |
|---|---|
| **Complete** | Weekly news pipeline with cost controls and frozen prompts (v1.6 default, v1.7 with market tags) |
| **Complete** | Scoring v1.3-indicator for 16 proposed cards; dashboard with six published weeks (Oct 19 – Nov 23, 2026) for FICC and ECS |
| **Complete** | Point-in-time Kalshi market box with candidate lists, outcome tracking and tests |
| **Complete** | Review page: Cards tab (score review, editable text, chain-step feedback, reason codes, model-feedback export) and News queue; business-line tabs, history with undo; demo admin sign-in |
| **Complete** | Live sharing of review decisions through GitHub; analyst-adjusted and denied cards reflected on the board; "Move to review" from the board |
| **Complete** | Daily public-data database job, release packaging and offline test suites (validation 396 tests, database 39 tests, plus prediction-market and quarterly-vulnerability suites) |
| **Partial** | Validation of the 31 newer chains: 10 partial numerical tests, 4 case reviews, 17 lacking dedicated data |
| **Complete** | Transmission chains for DAS (DTC Digital Asset Solutions / tokenization), prepared for the final presentation |
| **Partial** | DAS and Asset Services have chains built but are not yet scored (shown as "chains built" on the board) |
| **Not started** | Cards for RDS, WIS, ITP, DDA, Data Services and Consulting (shown as "planned"); DDA and Consulting lack public KPIs |
| **Partial** | Review decisions are shared through a GitHub file; importing them into the event register and scoring files is still a manual step |
| **Not started** | Production hosting, single sign-on, and integration with DTCC internal data |

## 7. Key deliverables

| Deliverable | Location |
|---|---|
| Source code (pipeline, scoring, export, tests) | `Capstone_Project/validation/`, `Capstone_Project/headlines/`, `Capstone_Project/prediction_markets/`, `docs/data/*.py` |
| Dashboard and review page | `docs/index.html`, `docs/review.html`, `docs/live_sync.js` (shared decisions: `docs/data/live_decisions.json`) |
| Published dashboard data | `docs/data/risk_output.json` |
| Scoring specifications and outputs | `Capstone_Project/results/scoring/` (v1.2 frozen; v1.3-indicator current) |
| Chain validation report | `Capstone_Project/results/chain_tests/REPORT.md` |
| Transmission chain catalog (v3) | `Capstone_Project/reports/transmission_chain_alignment_2026_10_21/output/` |
| Architecture and workflow diagram | `Capstone_Project/reports/workflow_report_2026_10_15/output/` (report, PNG and SVG) and §4 above |
| Research studies and notebooks | `Capstone_Project/risk_business_ml/` (one dated folder per study, each with its own README) |
| Shared database and daily job | `Capstone_Project/capstone_database/`, `.github/workflows/daily-data.yml` |
| Presentations | Leadership preview demo (Nov 11, 2026); final presentation (Dec 3, 2026), deck to be added under `Capstone_Project/reports/`; speaking script, slide preview and data request list in `Capstone_Project/reports/` |

## 8. Frameworks and standards

- **DTCC risk taxonomy** — every card carries one of DTCC's 12 risk families; families are display fields and never change a score.
- **S × V risk framework** — external shock times internal vulnerability; missing V is never filled with zero.
- **Pre-registration** — test and scoring specifications are frozen and committed before results are computed; amendments are dated and approved.
- **Statistical practice** — Spearman correlations with moving-block bootstrap intervals, Benjamini–Hochberg false-discovery control, HAC standard errors, explicit event windows; exploratory results are labelled as such.
- **Point-in-time discipline** — data is used only from the date it was available; Kalshi prices are taken as of each week's Sunday close.
- **Human-in-the-loop AI** — the model proposes, a person decides; prompts are versioned, outputs are cached and every charge is reserved and reconciled.
- **Provenance** — raw responses are stored with SHA-256 hashes, retrieval times and source URLs; manifests record how each derived file was built.

## 9. Data sources

All sources are public. No paid data or DTCC-internal data is used.

| Source | Used for | Access |
|---|---|---|
| Google News RSS; publisher RSS feeds | Weekly news candidates | Public RSS |
| Federal Reserve, SEC, CFTC, FINRA, ECB, BIS, ESMA, Federal Register, DTCC notices | Official news and rule changes | Public RSS / API |
| FRED (St. Louis Fed) | SOFR, EFFR, Treasury yields, credit spreads, VIX, mortgage rates | Public API |
| Office of Financial Research | Repo rates and volumes | Public API |
| Cboe; SEC fails-to-deliver | Equity volume, CNS fails | Public files |
| Freddie Mac PMMS; U.S. Treasury | Mortgage rates; auction results | Public files |
| DTCC Public Quantitative Disclosures and financial statements | Vulnerability (V) inputs | Public downloads |
| DTCC market and operations pages | Business-line activity and scale | Public web pages |
| Kalshi | Prediction-market prices for the market box | Public API, no key |
| AWS Bedrock (Anthropic model) | News classification and narrative drafting | DTCC-provided Bedrock API access; credentials are not stored in this repository |

## 10. Repository and documentation guide

**Location.** `github.com/BigJayJayHuang/DTCC-External-Risk-Intelligence`. `main` is the published branch; GitHub Pages serves `docs/`, and the daily workflow must live on `main`.

**Branching.** Work happens on short-lived feature branches (`feat/...`) merged into `main` by pull request. Frozen specifications and protected files are checked by the test suite, so a change to them is visible in review.

```
.
├── README.md                     ← this document
├── docs/                         ← published site (GitHub Pages)
│   ├── index.html                ← Risk Horizon dashboard
│   ├── review.html               ← analyst review page (Cards and News queue)
│   ├── live_sync.js              ← shares review decisions through docs/data/live_decisions.json
│   └── data/                     ← risk_output.json, export and validation scripts, data contract
├── frontend_demo/                ← sample and illustrative data for the dashboard (not published)
├── .github/workflows/            ← daily data update and offline test workflows
└── Capstone_Project/
    ├── validation/               ← weekly run, LLM classifier, scoring, narratives, tests
    ├── headlines/                ← headline clustering for the dashboard strip
    ├── prediction_markets/       ← Kalshi candidates, point-in-time market views
    ├── data/                     ← events, review sheets, narratives, Kalshi snapshots, market views
    ├── results/                  ← chain tests and scoring specifications/outputs
    ├── capstone_database/        ← shared SQLite database, collectors, query tools
    ├── risk_business_ml/         ← dated research studies (tests, models, simulations)
    ├── reports/                  ← chain catalogs, workflow report, presentation material
    ├── public_performance_data/  ← archived DTCC public disclosures
    ├── public_news_prototype/    ← first news collector (historical)
    ├── data_refresh_2026_10_14/  ← ten-business-line data refresh
    └── tools/                    ← packaging utilities
```

**Read these first**

1. This README, then [`Capstone_Project/README.md`](Capstone_Project/README.md).
2. [`Capstone_Project/data/events/WEEKLY_RUNBOOK.md`](Capstone_Project/data/events/WEEKLY_RUNBOOK.md) — how a week is run end to end.
3. [`Capstone_Project/results/scoring/v1.3_indicator/SCORING_SPEC_v1.3.md`](Capstone_Project/results/scoring/v1.3_indicator/SCORING_SPEC_v1.3.md) — the current scoring rules.
4. [`docs/data/README.md`](docs/data/README.md) — dashboard data format and publishing steps.
5. [`Capstone_Project/validation/LLM_CLASSIFIER.md`](Capstone_Project/validation/LLM_CLASSIFIER.md) — classifier design, prompts and cost controls.
6. [`Capstone_Project/prediction_markets/README.md`](Capstone_Project/prediction_markets/README.md) — the market box.

## 11. Setup and dependencies

**Tools.** Python 3.12+ (3.10 works for the offline tests), Git, `curl`, a modern browser. Optional: an AWS account with Bedrock access for live classification.

```bash
git clone https://github.com/BigJayJayHuang/DTCC-External-Risk-Intelligence.git
cd DTCC-External-Risk-Intelligence
```

**View the dashboard locally** (browsers block `fetch()` from `file://`):

```bash
cd docs && python3 -m http.server 8000
# open http://localhost:8000/ and http://localhost:8000/review.html
```

**Run the offline test suites** (no network, no keys):

```bash
cd Capstone_Project
python3 -m venv .venv-llm && .venv-llm/bin/pip install -r validation/requirements-llm.txt -r validation/requirements-review.txt
.venv-llm/bin/python -m unittest discover -s validation -t . -p "test_*.py"
(cd capstone_database && python3 -m unittest discover -s tests)
```

**Run a week** (from `Capstone_Project/`; see the runbook for the full checklist):

```bash
.venv-llm/bin/python -m validation.weekly_news_run --week-start 2026-11-23 --cap 3 --prompt-version v1.7
python3 ../docs/data/export_risk_output.py
python3 ../docs/data/validate_output.py ../docs/data/risk_output.json
```

**Query the shared database:**

```bash
cd Capstone_Project/capstone_database
python3 download_latest.py
python3 query.py --sql "SELECT * FROM market_daily WHERE series_id='SOFR' ORDER BY observation_date DESC LIMIT 10"
```

**Environment assumptions.**

- Live classification uses DTCC-provided AWS Bedrock access through an AWS SSO profile (`BEDROCK_PROFILE`, default `devx-bedrock`). Credentials are never stored in the repository; a new team needs its own authorized access.
- SEC downloads require `SEC_USER_AGENT="Organisation contact@email"` in the environment (SEC fair-access policy).
- Kalshi, FRED, OFR and the RSS sources need no key.
- Sharing review decisions with every board needs a fine-grained GitHub token for this repository only (Contents: read and write), pasted at review-page sign-in. It stays in that browser tab; without it, decisions stay in that browser. Every shared decision is a commit to `main`, so pull before pushing other work.

**Known friction points.**

- Some networks (corporate proxies, sandboxed cloud environments) block the Kalshi API (`external-api.kalshi.com`); the weekly run then skips the market box and logs it. Run from a normal internet connection to include it.
- FRED and some publisher sites fail intermittently; collectors retry and record failures instead of inventing values.
- Federal Register HTML and some publishers block automated full-text access; only metadata or summaries are used there.
- Run commands from the folder each README states; most scripts resolve paths relative to `Capstone_Project/`.

## 12. Paths not taken and alternatives considered

| Alternative | Why it was not adopted |
|---|---|
| A single machine-learning model that predicts risk scores end to end | Only ~23 quarters of public outcome data exist; any such model would overfit and could not be validated honestly. Rule-based S × V with pre-registered tests is transparent and auditable. |
| Fully automated publishing of AI-classified news | Classification errors on financial news are costly to trust; a reviewer approves every proposal. |
| An E (exposure) multiplier in the score | Exposure is checked qualitatively at the chain-entry step instead; a numeric E would imply member-level data the project does not have. |
| Filling data gaps with simulated values | Simulation is limited to links that have no observable data, and simulated V is excluded from the main ranking. |
| A social-media "hype" signal (X/Reddit chatter as a multiplier on the shock score) | Dropped for this phase: noisy, hard to source reliably and hard to validate. Kalshi prediction markets were used instead as a forward-looking, priced view of the same events. Kept as a future option (see §13). |
| Prediction markets as a direct score input | Market prices are shown as context and the factor stays off by default; only vetted topics with a clear lean may use it. |
| A database server or hosted backend | A static site plus a versioned SQLite snapshot keeps the system free to run, easy to audit and safe for a public repository. |

## 13. Recommendations for future work

| # | Recommendation | Effort |
|---|---|---|
| 1 | **Connect DTCC internal vulnerability data** (margin coverage, liquidity resources, operational KPIs) behind the existing V interface, replacing public proxies and enabling true point-in-time backtests. | High — data access and governance |
| 2 | **Extend scoring to the remaining business lines**: score DAS from its completed chains, then build chains and cards for RDS, WIS, ITP, Asset Services, DDA, Data Services and Consulting using the mapped data requirements. | Medium |
| 3 | **Move the review workflow server-side**: real sign-in (SSO) instead of the demo gate and per-reviewer tokens, instant updates on every device, and automatic import of card and news decisions into the event register and scoring files with an audit trail. | Medium |

Further options: add social-media sentiment (X/Reddit) as an extra news-enhancement signal alongside Kalshi, once it can be validated; keep collecting weekly runs to build an out-of-sample record for the classifier and chains; recalibrate thresholds annually; add a scheduled weekly job once the cost-reconciliation step is automated.

## 14. Limitations and responsible use

- Scores are **screening indicators**, not probabilities of loss, causal findings or statements about any DTCC member.
- Public proxies do not establish DTCC exposure; associations in the research folders are exploratory and labelled as such.
- The admin sign-in on `docs/review.html` is a **client-side demonstration gate** (demo account `admin` / `admin`); it provides no real security and must not protect sensitive data. Shared review decisions are written to a public file in this repository; analyst-adjusted scores on the board are previews, not published scores.
- News items and publisher names are reproduced as metadata (titles, links, dates); full articles are not redistributed.
- This repository is public. Do not commit credentials, internal DTCC information or private team documents.
