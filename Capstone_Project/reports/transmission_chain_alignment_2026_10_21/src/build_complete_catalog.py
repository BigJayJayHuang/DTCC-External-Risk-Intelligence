"""Append all uncovered reference chains while preserving the complete v2 catalog."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
from zipfile import ZipFile
import hashlib
import json
from docx import Document
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn
from build_documents import ROOT, OUT, REFERENCE, digest, dump, run_style, table, xml_signature
from reference_additions import TRANSLATIONS

QA = ROOT/'.qa/v3'
GROUPS = [('FICC','FICC'), ('ECS','ECS'), ('Asset Services','AssetSvc'), ('WIS','WIS')]

def put_paragraph(p, text):
    p.clear()
    run_style(p.add_run(text))

def before(anchor, text, style=None):
    p = anchor.insert_paragraph_before(style=style)
    run_style(p.add_run(text))
    return p

def add_chains(v2):
    existing = {c['chain_id'] for c in v2['chains']}
    missing = [(cid,row) for cid,row in v2['reference_catalog'].items() if cid not in existing]
    assert len(missing) == 31
    assert {cid for cid,row in missing} == set(TRANSLATIONS)
    result = []
    for cid, row in missing:
        cn = TRANSLATIONS[cid]
        indicator = row.get('Indicator to watch (optional)', '')
        result.append(dict(
            chain_id=cid, namespace='supplied_reference', legacy_ids=[],
            world_event={'CN':cn[0], 'EN':row['World event']},
            mechanism={'CN':cn[1], 'EN':row['Mechanism']},
            dtcc_process={'CN':cn[2], 'EN':row['DTCC process touched']},
            indicator_to_watch={'CN':cn[3], 'EN':indicator}, display_group=cid,
            introduced_in_version='v3', origin='previously_uncovered_supplied_reference',
            validation_status='not_tested_for_this_chain',
            data_readiness='not_assessed_for_this_chain',
            vulnerability_definition='not_selected',
            historical_results_inherited=False,
            source_reference_record=deepcopy(row)))
    return result

def create_doc(lang, v2, additions):
    source = OUT/f'Transmission_Chains_v2_{lang}.docx'
    doc = Document(source)
    section = deepcopy(doc.sections[0]._sectPr)
    old_tables = [xml_signature(t._tbl) for t in doc.tables[:2]]
    template = deepcopy(doc.tables[0]._tbl)
    title = 'Capstone Transmission Chain Catalog' if lang == 'CN' else 'Capstone Transmission Chain Catalog'
    put_paragraph(doc.paragraphs[0], title)
    put_paragraph(doc.paragraphs[1], 'October 21, 2026  Version v3' if lang == 'CN' else 'October 21, 2026  Version v3')
    opening_cn = [
        'This version covers all 45 example chains in the DTCC-provided file and keeps the 11 independent team extensions. None of the 25 v2 chains are removed and the 31 previously uncovered chains are added; all chains keep the three-step format of external event, mechanism and specific process.',
        'The complete catalog has 56 chains: FICC 23, ECS 26, Asset Services 4, WIS 3. Asset Services and WIS follow the business assignment in the reference file and are not placed under ECS just because the underlying entity is DTC or NSCC. The ID mapping of the original 22 hypotheses is kept.',
    ]
    opening_en = [
        'This catalog covers all 45 examples in the supplied DTCC document and retains the 11 independent team extensions. All 25 v2 routes are preserved, with 31 previously uncovered reference chains added. Every chain retains the world-event, mechanism, and specific-process format.',
        'The 56 routes comprise 23 FICC, 26 ECS, 4 Asset Services, and 3 WIS entries. Asset Services and WIS retain their reference business classifications rather than being assigned to ECS because they use DTC or NSCC. The mappings for all 22 original hypotheses remain available.',
    ]
    for p, text in zip(doc.paragraphs[2:4], opening_cn if lang=='CN' else opening_en):
        put_paragraph(p, text)
    # The original 25 rows and original validation prose remain untouched.
    heading = 'Complete Legacy Mapping' if lang=='CN' else 'Complete Legacy Mapping'
    anchor = next(p for p in doc.paragraphs if p.text == heading)
    before(anchor, 'Additional DTCC Reference Chains' if lang=='CN' else 'Additional DTCC Reference Chains', 'Heading 1')
    before(anchor,
        'All 31 entries below are newly added and have not undergone chain-specific data-readiness review or testing. Reference monitoring suggestions do not establish data availability. Similar events, macro signals, and tests of other businesses do not provide an inherited pass label.'
        if lang=='CN' else
        'All 31 entries below are newly added and have not undergone chain-specific data-readiness review or testing. Reference monitoring suggestions do not establish data availability. Similar events, macro signals, and tests of other businesses do not provide an inherited pass label.')
    for group,prefix in GROUPS:
        chains = [c for c in additions if c['chain_id'].startswith(prefix+'-')]
        label_cn = 'Asset services' if prefix=='AssetSvc' else group
        before(anchor, f'{label_cn} New {len(chains)} chains' if lang=='CN' else f'{group} Additions', 'Heading 2')
        rows = [[c['chain_id'],c['world_event'][lang],c['mechanism'][lang],c['dtcc_process'][lang]] for c in chains]
        headers=['ID','External event','Mechanism','Specific DTCC process'] if lang=='CN' else ['ID','World event','Mechanism','DTCC process touched']
        new_table=table(doc,template,headers,rows,[1.625]*4)
        anchor._p.addprevious(new_table._tbl)
    # Only version references outside the two retained chain tables are updated.
    for p in doc.paragraphs:
        if lang=='CN' and p.text=='Old IDs refer only to the v1 IDs used in the October 16, 2026 results. New IDs refer to this version; do not mix them.':
            put_paragraph(p,'Old IDs refer only to the v1 IDs used in the October 16, 2026 results. The new v2 IDs remain valid in v3; chains added in this round have no old test mapping and must not inherit historical results by matching ID.')
        elif lang=='EN' and p.text.startswith('Legacy IDs refer only to the v1 definitions used in the October 16 results.'):
            put_paragraph(p,'Legacy IDs refer to the v1 definitions used in the October 16 results. Revised v2 IDs continue in v3. Newly added chains have no legacy-test mapping and must not inherit historical results through an ID match.')
        elif 'The accompanying chain_registry_v2.json keeps' in p.text:
            put_paragraph(p,'The accompanying chain_registry_v3.json keeps the complete catalog and historical evidence. The new-chain list shows the 31 untested chains and the reference monitoring suggestions.')
        elif p.text.startswith('The companion chain_registry_v2.json preserves'):
            put_paragraph(p,'chain_registry_v3.json contains the complete catalog and legacy evidence. The additions guides list all 31 untested chains and monitoring suggestions.')
    mapping_table=doc.tables[-1]
    put_paragraph(mapping_table.rows[0].cells[1].paragraphs[0], 'Revised v3 ID' if lang=='CN' else 'Revised v3 ID')
    mapping_table.rows[0].cells[1].paragraphs[0].runs[0].bold=True
    assert [xml_signature(t._tbl) for t in doc.tables[:2]]==old_tables
    assert xml_signature(doc.sections[0]._sectPr)==xml_signature(section)
    assert [len(t.rows)-1 for t in doc.tables]==[10,15,13,11,4,3,22]
    doc.core_properties.title=title
    doc.core_properties.subject='Complete supplied reference coverage with retained team extensions'
    temp=QA/f'authored_v3_{lang}.docx'
    doc.save(temp)
    target=OUT/f'Transmission_Chains_v3_{lang}.docx'
    editable={'word/document.xml','docProps/core.xml'}
    with ZipFile(source) as base, ZipFile(temp) as authored, ZipFile(target,'w') as final:
        for info in base.infolist():
            final.writestr(info,authored.read(info.filename) if info.filename in editable else base.read(info.filename))
    with ZipFile(source) as base, ZipFile(target) as final:
        assert set(base.namelist())==set(final.namelist())
        assert all(base.read(n)==final.read(n) for n in base.namelist() if n not in editable)
    final_doc=Document(target)
    assert [xml_signature(t._tbl) for t in final_doc.tables[:2]]==old_tables
    return target

def write_guides(additions):
    for lang in ['CN','EN']:
        title='New Reference Chains and Monitoring Indicators' if lang=='CN' else 'New Reference Chains and Monitoring Indicators'
        lines=[f'# {title}', '',
            'October 21, 2026 v3: 31 additions, all untested; monitoring suggestions do not establish data availability.' if lang=='CN' else
            'October 21, 2026 v3: 31 additions, all untested; monitoring suggestions do not establish data availability.', '']
        for group,prefix in GROUPS:
            lines.extend(['## '+('Asset services' if lang=='CN' and prefix=='AssetSvc' else group),''])
            for c in additions:
                if not c['chain_id'].startswith(prefix+'-'): continue
                indicator=c['indicator_to_watch'][lang] or ('Not specified in the reference.' if lang=='CN' else 'Not specified in the reference.')
                lines.extend([f"### {c['chain_id']}",'',
                    c['world_event'][lang]+' '+c['mechanism'][lang], '',
                    ('Process: ' if lang=='CN' else 'Process: ')+c['dtcc_process'][lang], '',
                    ('Optional monitoring: ' if lang=='CN' else 'Optional monitoring: ')+indicator, ''])
        (OUT/f'New_Reference_Chains_v3_{lang}.md').write_text('\n'.join(lines),encoding='utf-8')

def main():
    QA.mkdir(parents=True,exist_ok=True)
    v2_path=OUT/'chain_registry_v2.json'
    v2=json.loads(v2_path.read_text())
    protected=[v2_path,OUT/'Transmission_Chains_v2_EN.docx',OUT/'Transmission_Chains_v2_EN.docx',REFERENCE]
    old_checks=json.loads((ROOT/'.qa/delivery_checks.json').read_text())
    assert digest(protected[1])==old_checks['CN_output_sha256']
    assert digest(protected[2])==old_checks['EN_output_sha256']
    protected_hashes={str(p):digest(p) for p in protected}
    dump(QA/'v2_hashes_before.json',protected_hashes)
    additions=add_chains(v2)
    chains=deepcopy(v2['chains'])+additions
    ids=[c['chain_id'] for c in chains]
    assert len(ids)==len(set(ids))==56
    assert set(v2['reference_catalog'])<=set(ids)
    assert {c['chain_id'] for c in chains if c['namespace']=='supplied_reference'}==set(v2['reference_catalog'])
    assert len([c for c in chains if c['namespace']=='team'])==11
    assert chains[:25]==v2['chains']
    group_counts=Counter(c['chain_id'].split('-')[0] if not c['chain_id'].startswith('TEAM-')
                         else c['chain_id'].split('-')[1] for c in chains)
    assert dict(group_counts)==dict(FICC=23,ECS=26,AssetSvc=4,WIS=3)
    registry=deepcopy(v2)
    registry.update(version='v3',previous_version='v2',chains=chains,
        newly_added_chain_ids=[c['chain_id'] for c in additions],
        reference_coverage=dict(reference_rows=45,covered_reference_rows=45,missing_reference_ids=[]),
        business_counts=dict(group_counts),
        safe_result_join_keys=['definition_version','chain_id'],
        status_note='All v2 rows and all legacy evidence are unchanged. All 31 reference additions are untested; no historical results are inherited through matching IDs.')
    dump(OUT/'chain_registry_v3.json',registry)
    (QA/'artifact.md').write_text((ROOT/'.qa/artifact.md').read_text()+'''

## v3 authorized addition
The user requests adding every uncovered chain in the supplied reference. Start from each
verified v2 DOCX, retaining its two original chain tables and all 22 legacy mapping records.
Replace title, opening scope/counts, version labels, and registry filename only. Insert four
new tables before the legacy mapping: 13 FICC, 11 ECS, 4 Asset Services, 3 WIS. All new rows
are untested and retain the reference English verbatim with a faithful Chinese translation.
All 45 reference IDs must be covered once; preserve the 11 TEAM entries and all 25 v2 routes.
Only word/document.xml and docProps/core.xml may change from v2. v2 deliverables remain unchanged.
''',encoding='utf-8')
    outputs=[create_doc(lang,v2,additions) for lang in ['CN','EN']]
    write_guides(additions)
    assert all(digest(p)==h for p,h in protected_hashes.items())
    baseline=json.loads((ROOT/'.qa/source_hashes_before.json').read_text())
    assert all(digest(p)==h for p,h in baseline.items())
    checks=dict(total_chains=56,reference_chains_covered=45,team_extensions_retained=11,new_additions=31,
        new_chains_all_untested=True,business_counts=dict(group_counts),
        all_25_v2_rows_unchanged=True,all_22_legacy_mappings_unchanged=True,
        numerical_results_recomputed=False,v2_files_unchanged=True,legacy_evidence_unchanged=True,
        output_files=[str(p) for p in outputs],render_review='pending')
    dump(QA/'delivery_checks.json',checks)
    print(json.dumps(checks,ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
