# DTCC historical public performance materials

Collection date: **October 5, 2026** (US Eastern). Original files are organized by content; their PDF or Excel data was not modified.

## What was downloaded

Files for **111 source links** were obtained; after deduplicating by content checksum there are **110 distinct original files**.

| Material | Files | Coverage |
|---|---:|---|
| FICC financial reports | 26 | 2020–2025 annual reports and historical quarterly reports listed on the website, latest 2026 Q2; the earliest annual report includes 2019 comparatives |
| NSCC financial reports | 20 | 2020–2024 annual reports and downloadable historical quarterly reports, latest 2026 Q2; the earliest annual report includes 2019 comparatives |
| DTC financial reports | 19 | Downloadable historical annual and quarterly reports, latest 2026 Q2; the earliest downloaded annual report is 2021, including 2020 comparatives |
| FICC / NSCC quarterly quantitative disclosures | 44 | 2020 Q4–2026 Q2, 23 quarters in total; 22 PDFs, 22 Excel |
| DTCC group report with a mislabelled title on the website | 1 | Actually DTCC 2023 Q2; stored separately and not counted as FICC or ECS business data |

In total **88 PDFs and 22 Excel files**. 109 are in scope for this business material, and 1 is a group report reached through a mislabelled link.

## Where to find the files

- `financial_statements/`: historical financial PDFs for FICC, NSCC and DTC; file names show the entity and reporting period.
- `quantitative_disclosures/`: original quantitative disclosure PDF/Excel files for 23 quarters.
- `flagged_source_records/`: mislabelled file that is actually a group report.
- [All files and source catalog](Download_Index.md): local entry and official source for each original file.
- `source_manifest.json`: file source, website date, actual reporting period, collection time, checksum, and entity and format checks.
- `collection_summary.json`: download counts and coverage.
- `unavailable_and_metadata_issues.json`: download-check records for broken links, wrong labels and earlier reports.
- `historical_download_inventory.json`: all 189 records from the two website catalogs at collection time.
- `historical_download_queue.json`: final download status of the 118 relevant catalog records, including duplicate and mislabelled entries.

## What can be extracted from this data

Financial reports provide legal-entity revenue, expenses, profit, balance sheet, equity and cash flow. Quantitative disclosures provide clearing business scale, margin, credit risk, liquidity risk, margin back-testing, business risk and operations metrics; the exact fields vary with the disclosure template. This stage stores original evidence and metadata; no unified indicator time series or machine-learning training data has been produced yet.

## Download gaps

All 117 distinct relevant download links listed on the website were attempted: 111 succeeded and 6 returned access denied:

- **DTC Financial Statements 2020 and 2019**: the current download link on the website returns HTTP 403 (access denied); the original file has not been obtained.
- **DTC Financial Statement Q1 2021**: the current download link on the website returns HTTP 403 (access denied); the original file has not been obtained.
- **DTC Annual Financial Statements 2022 and 2021**: the current download link on the website returns HTTP 403 (access denied); the original file has not been obtained.
- **DTC Annual Financial Statements 2023 and 2022**: the current download link on the website returns HTTP 403 (access denied); the original file has not been obtained.
- **NSCC Financial Statements Q3 2021**: the current download link on the website returns HTTP 403 (access denied); the original file has not been obtained.
- **NSCC Financial Statements Q3 2024**: the current download link on the website returns HTTP 403 (access denied); the original file has not been obtained.

In addition, the current catalog does not list the NSCC 2025/2024 annual reports; the old official address found by search returns 404. The 2024 Q4 quantitative disclosure has only a PDF and no Excel; 2020 Q4 has only Excel and no PDF. At least one format was obtained for each of the 23 quarters.

Old official addresses found by search for the earlier DTC 2019/2018 annual reports, the 2019 Q4 quantitative disclosure and the DTCC 2019 annual report also return 404. This describes what could actually be obtained in this run; it does not mean the earlier reports never existed.

## Website labelling issues corrected

1. One “NSCC 2025 Q2” link is actually the **DTCC group 2023 Q2** report. The file is kept in a separate folder and not included in NSCC 2025 data; the correct NSCC 2025 Q2 file was also downloaded.
2. One link labelled “2025 Q2 Excel” is actually the **2024 Q2 PDF**, which also appears under the correct 2024 Q2 catalog entry. It is stored according to its actual content with both source records kept; the correct 2025 Q2 Excel was also downloaded.
3. 2026 Q1 Excel two different links returned identical content; they were merged into one original file, keeping both source addresses.

## Definitions to keep in mind

- FICC is a project business line; ECS covers NSCC clearing and DTC settlement. The services covered by the NSCC/DTC legal-entity financial reports are not exactly ECS, so they must not be added together and called ECS-specific revenue or profit.
- Quantitative disclosures keep the original NSCC and FICC GSD/MBSD definitions; this set of files is not a DTC quantitative disclosure.
- The data observation period, the date shown on the website and the actual collection time are recorded separately. Prior-year comparatives in an annual report are not a separate prior-year publication.
- Annual metrics, quarter-end values, quarterly averages and trailing-12-month metrics in quantitative disclosures must be handled separately and not all treated as current-quarter data.
- Quarterly or annual data must not be treated as observed weekly or monthly business performance.

## Official download pages

- [Financial Statements: financial reports](https://www.dtcc.com/legal/financial-statements)
- [Policy & Compliance: quarterly quantitative disclosures](https://www.dtcc.com/legal/policy-and-compliance)

Original files and the final catalog are packaged as `DTCC_Historical_Public_Data_2026-10-05.zip`. The earlier `DTCC_Public_Data_Progress_2026-10-05.zip` is kept as a progress snapshot of the first 15 files.
