# Capstone public information collection prototype

This is the first data-collection sample written for the External Risk Intelligence & Horizon-Scanning project.
It reads public RSS feeds that institutions publish, normalizes the sources into one format, keeps the raw evidence, and detects duplicate documents and content revisions.

**Open `output/preview.html` first to see actual results, then read the code.**

This version has been run locally; it was not deployed to DevX AWS and created no cloud resources. Source selection is described in [SOURCES.md](SOURCES.md).

## Run

Requires Python 3.10 or later. It uses only the Python standard library: no third-party packages and no API key.

```bash
cd "/Users/shanpeiyuan/Capstone Project/public_news_prototype"
python3 collect.py
```

Windows or a cloud environment, go to this folder and run `python collect.py` or `python3 collect.py`.

By default it reads 5 official feeds and keeps at most 20 valid, deduplicated records per source, preferring newer records with a known publication time.
RSS only covers the recent window that publishers provide; it is not a complete historical database and does not guarantee coverage of every announcement that day.

Run a single source:

```bash
python3 collect.py --only fed_press --limit 10
```

The program does not log in to websites, bypass paywalls or access internal systems. It requests each feed once and does not download full articles one by one.
Access denials, rate limits, timeouts or non-RSS responses are logged and the other sources continue. Exit codes: 0 all succeeded, 2 partial success, 1 all failed.
For network errors, first check domain access, egress configuration and source service status from the run report; access restrictions must not be bypassed.

## How the program works

```text
sources.json feed URLs in
    ↓ fetch: downloads the public XML and saves the raw response and fetch time
    ↓ parse_feed: parses title, summary, source link and original publication time
    ↓ clean / normalize_date: cleans HTML and normalizes time zones
    ↓ candidate_tags: proposes candidate business labels from keyword hits, with the basis
    ↓ upsert: detects new documents, duplicates and content revisions
    ↓ SQLite + JSONL + Results page for local browsing
```

Day-to-day maintenance is mainly: whether sources are reachable, whether text and date fields are complete, whether there are duplicates, and whether sample labels need changes.

## Output files

| File | Purpose |
|---|---|
| `output/preview.html` | Double-click to view this run in a browser; click a title to open the source |
| `output/latest_documents.jsonl` | Data from this run, one JSON per line, for teammates to load into analysis programs |
| `output/latest_run_report.json` | Success/failure per source, new/updated/unchanged counts and latest publication time |
| `output/news.sqlite3` | Cumulative cross-run deduplicated document table and content-revision history |
| `output/runs/<Run ID>/raw/` | Raw XML, response metadata and content hashes for this run |
| `output/runs/<Run ID>/documents.jsonl` | Snapshot of this collection run; later runs do not overwrite it |
| `output/runs/<Run ID>/run_report.json` | Source health for that run |

`latest_*` and the preview show only **this run**; failed sources are not silently replaced with old data, and cumulative data remains in SQLite and historical snapshots.
`raw_file` Relative to `output/` to locate the raw evidence.`documents` stores the latest observation;`versions` stores a record every time the content changes.

Python Read the results:

```python
import json
from pathlib import Path

documents = [json.loads(line) for line in
             Path("output/latest_documents.jsonl").read_text(encoding="utf-8").splitlines()]
for document in documents[:3]:
    print(document["title"], document["url"])
```

## Core fields

| Field | Meaning |
|---|---|
| `document_id` | Stable hash of source ID + normalized source URL |
| `source_id` / `source_name` | Publisher |
| `url` / `source_feed_url` | Source article and feed URL |
| `title` / `source_summary` | Original title and the summary the publisher provides in RSS |
| `published_at_raw` / `published_at_utc` | Raw source time and normalized UTC time; left empty when missing or when the time zone is unknown |
| `collected_at_utc` | When this download finished; must not be used as the article publication time |
| `event_time` / `effective_time` | Event/effective time; not extracted yet, always null |
| `business_lines_candidate` / `risk_families_candidate` | Rule-based first-pass screening, not a validated risk judgment |
| `tag_evidence` / `tag_rule_version` | Matched terms, rules and version |
| `quality_flags` | Missing summary, summary repeating the title, summary apparently truncated, date anomalies, etc. |
| `change_status` | This observation is new / updated / unchanged |
| `revision` / `content_hash` | Document content version and hash |
| `review_status` | Currently all unreviewed, awaiting human review |

`severity` and `impact_analysis` are currently null.`ai_generated=false` means collection and classification did not call a generative model; it does not mean the code was written without AI assistance.
Risk categories are the prototype own proposal and must be agreed with teammates and the sponsor.

## Limits of this sample

- The unit of collection is the **document**. Multiple reports about the same event are not yet merged, so document counts must not be read as event counts or risk intensity.
- Deduplication only covers documents with the same normalized URL within the same source. Reposts at different URLs and duplicate news across sources are not merged automatically.
- Only RSS titles and summaries are read; full article text is not fetched. Some sources have no summary, and some summaries equal the title or are truncated; the field hints show this.
- Candidate labels come from simple keyword matching; “unmatched” does not mean irrelevant, and a hit does not mean there is a business impact. DAS and DDA are stored separately; broad digital-asset terms may hit both and need human separation.
- A change in the title, summary or source time of the same URL creates a new version; if the full text changes but the RSS does not, this version cannot detect it.
- RSS An item dropping out of the recent list does not mean the event was withdrawn or the risk has gone away.
- The latest article publication time per source is shown in the report; a successful fetch does not mean the content is fresh enough or that coverage is complete.
- No automatic generation of “how an event affects DTCC” causal explanations or severity. That requires full-text evidence, business context and human validation.
- Single-process local prototype; do not run several collector instances concurrently. Production scheduling, automatic retries, historical backfill and event clustering are not implemented.

## Tests

```bash
python3 -m unittest -v
```

Synthetic tests run in a temporary folder and check time zones, missing dates, HTML error pages, unsafe links, label word boundaries, repeated runs, version retention and partial failure.
Real run data is in `output/`; test data never mixes into it.

## Later use on DevX AWS

The program itself can move into an approved DevX work environment that supports Python; your AWS permissions, internet egress and specific services have not been verified yet.
First run one source manually in that environment and confirm where data is stored; then choose the compute, storage and scheduling options the organization allows.
Do not treat the local SQLite multi-process write pattern as a cloud production design.

Follow the DevX rules you provided: use only data that meets the White classification requirements; being publicly readable does not automatically mean classification has been confirmed.
This prototype does not connect to the DTCC intranet and contains no client/member data or credentials; public website links are source citations, not names of cloud resources.
When creating resources in future, use the official business-unit prefix and tags, control cost, and avoid prohibited words in names.
DevX may be wiped; keep code, configuration, samples and demos in a persistent location the organization allows.
