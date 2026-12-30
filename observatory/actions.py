"""Compare the board to PubMed XML saved by the reviewer. No network or writes."""
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

def compare(papers, xml):
    records = {}
    for r in ET.parse(xml).iter('PubmedArticle'):
        pm = int(r.findtext('MedlineCitation/PMID'))
        if pm in records:
            raise ValueError(f'Duplicate PMID {pm}')
        dois = {d.text.lower() for d in r.findall("PubmedData/ArticleIdList/ArticleId[@IdType='doi']") if d.text}
        refs = {(x.get('RefType'), int(x.findtext('PMID')))
                for x in r.findall('MedlineCitation/CommentsCorrectionsList/CommentsCorrections')
                if x.findtext('PMID')}
        records[pm] = dois, refs
    for p in papers:
        pm = p['pmid']
        notes = []
        dois, refs = records.get(pm, (set(), set()))
        if pm not in records:
            notes.append('missing article')
        elif p['doi'].lower() not in dois:
            notes.append('verify article DOI')
        for kind, nid in p['notices']:
            removal = kind in {'Retraction', 'Withdrawal'}
            forward, back = ('RetractionIn','RetractionOf') if removal else ('ErratumIn','ErratumFor')
            if nid not in records:
                notes.append(f'missing notice {nid}')
                continue
            ndoi, nrefs = records[nid]
            if p.get('role') == 'Notice' and p['repair'].lower() not in ndoi:
                notes.append(f'verify notice DOI {nid}')
            if (forward,nid) not in refs or (back,pm) not in nrefs:
                notes.append(f'check direction {nid}')
        known = {n for _,n in p['notices']}
        for rel,n in sorted(refs):
            if rel in {'RetractionIn','ErratumIn','ExpressionOfConcernIn','UpdateIn','CorrectedandRepublishedIn'} and n not in known:
                notes.append(f'review additional {rel} {n}')
        if not p['notices']:
            notes.append('publisher check remains open')
        yield {'pmid':pm,'review':notes or ['encoded links present, read notice scope']}

if __name__ == '__main__':
    data = (Path(__file__).resolve().parents[1]/'docs/actions-data.js').read_text()
    papers = json.JSONDecoder().raw_decode(data.split('const evidence = ')[1])[0]['papers']
    if len(sys.argv)==1:
        print(','.join(str(n) for p in papers for n in [p['pmid'],*[i for k,i in p['notices']]]))
    else:
        print(json.dumps(list(compare(papers,sys.argv[1])), indent=2))
