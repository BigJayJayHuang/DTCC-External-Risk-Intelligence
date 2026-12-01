"""Build an inspectable catalog and ZIP without changing original document bytes."""
from pathlib import Path
from datetime import datetime, timezone
from hashlib import sha256
from zipfile import ZipFile, ZIP_DEFLATED
import json, shutil, collections, re, calendar

ROOT=Path(__file__).resolve().parents[1]
progress=ROOT/'collection_support/historical_collection_progress.json'
collection=json.loads(progress.read_text())
initial=json.loads((ROOT/'source_manifest.json').read_text())
backup=ROOT/'collection_support/initial_source_manifest.json'
if not backup.exists():backup.write_text(json.dumps(initial,ensure_ascii=False,indent=2))
records=collection['files']
groups=collections.defaultdict(list)
for record in records:
    if record.get('file'):groups[record['sha256']].append(record)
documents=[]
superseded=ROOT/'collection_support/superseded_download_paths'
for digest,group in groups.items():
    first=group[0]
    year=first['actual_year'];quarter=first['actual_quarter'];entity=first['actual_entity'];extension=first['actual_format']
    if first['document_kind']=='public_quantitative_disclosure':
        folder='quantitative_disclosures';stem=f'DTCC_PQD_{year}_Q{quarter}'
        document_period=f'{year} Q{quarter}';comparative_year=None
    else:
        source_title=first['listing_records'][0]['title']
        is_quarter=bool(re.search(r'\bQ[1-4]\b',source_title))
        if is_quarter:
            stem=f'{entity}_Q{quarter}_{year}';document_period=f'{year} Q{quarter}';comparative_year=year-1
        else:
            stem=f'{entity}_Annual_{year}_{year-1}';document_period=f'{year}/{year-1} Annual';comparative_year=year-1
        folder='flagged_source_records' if entity=='DTCC' else 'financial_statements'
    canonical=f'{folder}/{stem}.{extension}'
    target=ROOT/canonical;target.parent.mkdir(exist_ok=True)
    origins={r['file'] for r in group}
    if target.exists():assert sha256(target.read_bytes()).hexdigest()==digest,(canonical,'Name collision')
    else:shutil.copy2(ROOT/first['file'],target)
    assert sha256(target.read_bytes()).hexdigest()==digest
    for origin in origins:
        if origin!=canonical:
            path=ROOT/origin
            if path.exists():
                parked=superseded/origin;parked.parent.mkdir(parents=True,exist_ok=True)
                if not parked.exists():shutil.move(path,parked)
    listing_records=[]
    for record in group:
        record['file']=canonical
        for listing in record['listing_records']:
            entry=dict(listing)
            entry.pop('status',None);entry.pop('local_file',None)
            years=re.findall(r'\b20\d{2}\b',entry['title'])
            expected_entity=entry['title'].split()[0] if entry['category']=='financial_statements' else 'FICC and NSCC'
            issues=[]
            if expected_entity!=entity:issues.append('entity_mismatch')
            if years and int(years[0])!=year:issues.append('reporting_year_mismatch')
            q=re.search(r'\bQ([1-4])\b',entry['title'])
            if q and int(q[1])!=quarter:issues.append('quarter_mismatch')
            if entry['format']!=extension:issues.append('file_format_mismatch')
            entry['metadata_issues']=issues
            entry['listing_matches_document']=not issues
            listing_records.append(entry)
    usable=entity!='DTCC' and any(x['listing_matches_document'] for x in listing_records)
    documents.append(dict(file=canonical,sha256=digest,bytes=first['bytes'],actual_format=extension,
        actual_entity=entity,document_kind=first['document_kind'],reporting_year=year,reporting_quarter=quarter,
        reporting_period=document_period,comparative_year= comparative_year if first['document_kind']=='financial_statements' else None,
        report_period_end=f'{year}-{quarter*3:02d}-{calendar.monthrange(year,quarter*3)[1]}',
        collection_timestamps_utc=sorted({x['collected_at_utc'] for x in group}),
        source_urls=sorted({x['download_url'] for x in group}),source_listing_records=listing_records,
        usable_for_requested_business=usable,scope='NSCC/FICC GSD/MBSD; preserve metric-specific windows' if first['document_kind']=='public_quantitative_disclosure' else 'Legal entity; not a standalone ECS segment',
        verification='Original file format, readability/integrity, entity and reporting period checked',
        pages=first.get('pages'),sheet_names=first.get('sheet_names'),cover_excerpt=first['cover_excerpt']))

documents.sort(key=lambda x:(x['document_kind'],x['actual_entity'],-x['reporting_year'],-x['reporting_quarter'],x['file']))
failures=[x for x in records if not x.get('file')]
metadata_issues=[dict(title=x['title'],listed_date=x['listed_date'],download_url=x['download_url'],
    actual_file=d['file'],actual_period=d['reporting_period'],actual_entity=d['actual_entity'],issues=x['metadata_issues'])
    for d in documents for x in d['source_listing_records'] if x['metadata_issues']]
legacy_urls=[
 ('NSCC Annual 2025/2024','https://www.dtcc.com/-/media/Files/Downloads/legal/financials/2025/NSCC-Financial-Statements-Annual-2025.pdf'),
 ('DTC Annual 2019/2018','https://www.dtcc.com/-/media/Files/Downloads/legal/financials/2020/DTC-Annual-Financial-Statements-2019-and-2018-SEC-Filing-022820.pdf'),
 ('PQD 2019 Q4','https://www.dtcc.com/-/media/Files/Downloads/legal/policy-and-compliance/CPMI-IOSCO-Quantitative-Disclosure-Results-2019-Q4-1.pdf'),
 ('DTCC Annual 2019/2018','https://www.dtcc.com/annuals/2019/pdf/dtcc-2019-annual-financial-statements.pdf')]
checks=[dict(title=t,url=u,http_status=404,checked_date_local='2026-10-05',status='unavailable') for t,u in legacy_urls]
summary={'collection_date_local':'2026-10-05','timezone':'America/New_York','unique_original_documents':len(documents),
         'successful_source_urls':sum(bool(x.get('file')) for x in records),'failed_source_urls':len(failures),
         'duplicate_content_downloads':sum(bool(x.get('file')) for x in records)-len(documents),
         'document_counts_by_entity':dict(collections.Counter(x['actual_entity'] for x in documents)),
         'document_counts_by_format':dict(collections.Counter(x['actual_format'] for x in documents)),
         'valid_business_documents':sum(x['usable_for_requested_business'] for x in documents),
         'quantitative_quarters':sorted({x['reporting_period'] for x in documents if x['document_kind']=='public_quantitative_disclosure'}),
         'earliest_financial_data_year_FICC_NSCC':2019,'earliest_financial_data_year_DTC':2020,
         'earliest_quantitative_disclosure_report':'2020 Q4','latest_quarterly_report':'2026 Q2',
         'metadata_issue_listing_records':len(metadata_issues)}
manifest={**collection,'source_restriction':'Public official DTCC files only; no private uploads or AWS changes',
    'release_time_note':'Portal listed_date, report period and collection timestamps are different fields. The first public release time was not independently verified.',
    'scope_warning':'ECS is represented by NSCC clearing and DTC settlement, but legal-entity financial reports are not standalone ECS business-line results. Do not sum their profits as ECS-only performance. PQD covers FICC and NSCC, not DTC.',
    'summary':summary,'files':records,'documents':documents,'unavailable_downloads':failures,
    'metadata_issue_records':metadata_issues,'legacy_link_checks':checks,
    'coverage_limits':['Current portal financial reports start with 2020 annuals. Tested older indexed public links return 404; this is not a claim that earlier reports never existed.',
                       'Six financial source URLs return HTTP 403. One was also checked with its official browser download button and displayed Access Denied; no access controls were bypassed.',
                       'NSCC Annual 2025/2024 not listed in the inspected current portal; indexed legacy link returns 404.',
                       '2024 Q4 PQD has PDF but no listed XLSX; 2020 Q4 PQD has XLSX but no listed PDF.',
                       'Monthly or weekly business performance cannot be inferred as observed data from quarterly/annual reports.']}
(ROOT/'source_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
progress.write_text(json.dumps(collection,ensure_ascii=False,indent=2))
(ROOT/'collection_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
(ROOT/'unavailable_and_metadata_issues.json').write_text(json.dumps({'unavailable_downloads':failures,'metadata_issue_records':metadata_issues,'legacy_link_checks':checks},ensure_ascii=False,indent=2))
url_records={x['download_url']:x for x in records}
queue=json.loads((ROOT/'historical_download_queue.json').read_text())
for listing in queue:
    result=url_records[listing['download_url']]
    listing['status']=result['status']
    if result.get('file'):listing['local_file']=result['file']
    else:listing['error']=result.get('error');listing.pop('local_file',None)
(ROOT/'historical_download_queue.json').write_text(json.dumps(queue,ensure_ascii=False,indent=2))

gap_lines=[]
for x in failures:
    title=x['listing_records'][0]['title']
    gap_lines.append(f"- **{title}**: the current download link on the website returns HTTP 403 (access denied); the original file has not been obtained.")
counts=summary['document_counts_by_entity']
readme=f'''# DTCC Historical public performance materials

Collection date: **October 5, 2026** (US Eastern). Original files are organized by content; their PDF or Excel data was not modified.

## What was downloaded

Files for **111 source links** were obtained; after deduplicating by content checksum there are **110 distinct original files**.

| Material | Files | Coverage |
|---|---:|---|
| FICC financial reports | {counts['FICC']} | 2020—2025 annual reports and historical quarterly reports listed on the website, latest 2026 Q2; the earliest annual report includes 2019 comparatives |
| NSCC financial reports | {counts['NSCC']} | 2020—2024 annual reports and downloadable historical quarterly reports, latest 2026 Q2; the earliest annual report includes 2019 comparatives |
| DTC financial reports | {counts['DTC']} | downloadable historical annual and quarterly reports, latest 2026 Q2; the earliest downloaded annual report is 2021, including 2020 comparatives |
| FICC / NSCC quarterly quantitative disclosures | {counts['FICC and NSCC']} | 2020 Q4—2026 Q2, 23 quarters in total; 22 PDFs, 22 Excel |
| DTCC group report with a mislabelled title on the website | {counts['DTCC']} | actually DTCC 2023 Q2; stored separately and not counted as FICC or ECS business data |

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

{chr(10).join(gap_lines)}

In addition, the current catalog does not list the NSCC 2025/2024 annual reports; the old official address found by search returns 404. The 2024 Q4 quantitative disclosure has only a PDF and no Excel; 2020 Q4 has only Excel and no PDF. At least one format was obtained for each of the 23 quarters.

Old official addresses found by search for the earlier DTC 2019/2018 annual reports, the 2019 Q4 quantitative disclosure and the DTCC 2019 annual report also return 404. This describes what could actually be obtained in this run; it does not mean the earlier reports never existed.

## Website labelling issues corrected

1. One“NSCC 2025 Q2”link is actually the **DTCC group 2023 Q2** report. The file is kept in a separate folder and not included in NSCC 2025 data; the correct NSCC 2025 Q2 file was also downloaded.
2. One link labelled“2025 Q2 Excel”is actually the **2024 Q2 PDF**, which also appears under the correct 2024 Q2 catalog entry. It is stored according to its actual content with both source records kept; the correct 2025 Q2 Excel was also downloaded.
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
'''
(ROOT/'Historical_Materials_Guide.md').write_text(readme)
(ROOT/'Saved_Progress_and_Resume_Download_Guide.md').write_text('# Progress updated\n\n Historical downloads and file organization are complete. See [Historical materials guide](Historical_Materials_Guide.md) and [Download index](Download_Index.md).\n\n Original reports were deduplicated to 110 files; 6 website links returned access denied. The specific gaps are in the latest guide and catalog.\n')

index=['# Original file download index','','Collection date: 2026-10-05. All files keep their original bytes; the original website titles may differ from the actual files, see the guide.','']
for heading,entity,kind in [('FICC financial reports','FICC','financial_statements'),('NSCC financial reports','NSCC','financial_statements'),('DTC financial reports','DTC','financial_statements'),('Quarterly quantitative disclosures (FICC / NSCC)','FICC and NSCC','public_quantitative_disclosure'),('Mislabelled-link files','DTCC','financial_statements')]:
    index+=['## '+heading,'','| Actual reporting period | Format | Local original file | Official download source |','|---|---|---|---|']
    for d in documents:
        if d['actual_entity']==entity and d['document_kind']==kind:
            name=Path(d['file']).name
            links=';'.join(f'[Source {i+1}]({u})' for i,u in enumerate(d['source_urls']))
            index.append(f"| {d['reporting_period']} | {d['actual_format'].upper()} | [{name}]({d['file']}) | {links} |")
    index.append('')
index+=['## Website files not obtained','',*gap_lines,'','Details of entity, date and format mislabelling are in `unavailable_and_metadata_issues.json`.']
(ROOT/'Download_Index.md').write_text('\n'.join(index)+'\n')
checkpoint=json.loads((ROOT/'collection_checkpoint.json').read_text())
checkpoint.update(saved_at_utc=datetime.now(timezone.utc).isoformat(),status='all_identified_links_attempted_available_files_collected',
    downloaded_and_verified_files=110,downloaded_source_urls=111,failed_source_urls=6,pending_listing_records=0,
    next_steps=['If missing original reports are needed, ask the project contact for fresh public download links; do not bypass Access Denied.',
                'Extract and normalize selected metrics with page/sheet evidence, units and observation windows before analysis.'],
    earliest_financial_report_listed='2020 annuals downloaded for FICC/NSCC, with 2019 comparative data; DTC 2020 annual link is inaccessible.',
    earliest_quantitative_disclosure_listed='2020 Q4 XLSX downloaded and checked.')
(ROOT/'collection_checkpoint.json').write_text(json.dumps(checkpoint,ensure_ascii=False,indent=2))

archive=ROOT.parent/'DTCC_Historical_Public_Data_2026-10-05.zip'
include=[ROOT/d['file'] for d in documents]
include += [ROOT/name for name in ('Historical_Materials_Guide.md','Download_Index.md','source_manifest.json','collection_summary.json','unavailable_and_metadata_issues.json','historical_download_inventory.json','historical_download_queue.json','collection_checkpoint.json')]
with ZipFile(archive,'w',compression=ZIP_DEFLATED) as z:
    for path in include:z.write(path,Path(ROOT.name)/path.relative_to(ROOT))
with ZipFile(archive) as z:
    assert z.testzip() is None
    assert len(z.namelist())==len(include)
    for d in documents:
        payload=z.read(str(Path(ROOT.name)/d['file']))
        assert sha256(payload).hexdigest()==d['sha256']
    packed=json.loads(z.read(str(Path(ROOT.name)/'source_manifest.json')))
    assert packed['summary']['unique_original_documents']==len(documents)
print(json.dumps({'summary':summary,'archive':str(archive),'archive_bytes':archive.stat().st_size,'archive_entries':len(include),'zip_integrity_and_original_sha256_verified':True},ensure_ascii=False),flush=True)
