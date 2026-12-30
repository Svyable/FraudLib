"""Read public aggregate statements and check PubMed links to updates."""
import hashlib, json, re, requests
from pathlib import Path
import xml.etree.ElementTree as ET

def fetch(url, expected=None, **params):
    r=requests.get(url,params=params,timeout=60)
    r.raise_for_status()
    print('SHA',url.split('/')[-1],hashlib.sha256(r.content).hexdigest())
    if expected:
        assert hashlib.sha256(r.content).hexdigest()==expected, 'Source version changed. Review and preserve the old snapshot.'
    return ET.fromstring(r.content)

def clean(node):
    return ' '.join(''.join(node.itertext()).split()).translate(str.maketrans('–−','--'))

if __name__=='__main__':
    data=json.loads(Path('docs/evidence-map.json').read_text())
    doc=fetch('https://pmc-oa-opendata.s3.amazonaws.com/PMC12947078.1/PMC12947078.1.xml',
              expected=data['scope']['pmcXML'])
    assert doc.findtext('.//article-id[@pub-id-type="pmid"]')=='41746629'
    body=' '.join(clean(p) for p in doc.findall('.//body//p'))
    for h in data['landmarks']:
        assert f"{h['living']} of 360 living patients ({h['printed']}%) had more than {h['years']} years" in body
    for token in ('262 (83%)','41 events (8%)','13 (2%)','171 deaths (84','87 in the CHOP-RIT',
                  '0 to 1 (52%', 'high FLIPI scores (3-5) was 36%','last contact'):
        assert token in body, token
    table,=[clean(t) for t in doc.iter('table-wrap') if 'Cure Rate Estimates' in clean(t)]
    assert 'Low (0-1)47 (30-65)' in table and 'High (3-5)30 (17-48)' in table
    print('PMC full-text checks passed')
    ids={str(z['pmid']):data['graph']['trial'] for z in data['reports']}
    ids.update({str(p):c['trial'] for c in data['controls'] for p in c['reports']})
    pub=fetch('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi',
            db='pubmed',retmode='xml',id=','.join(sorted(ids)))
    tokens={'23233710':['80%','76%','97%','93%'],'29356608':['56%','42%','75%','81%'],
        '41746629':['47%','34%'],'38471061':['0.679','0.515'],
        '24691606':['79%','74%'],'18003960':['0.77'],'18946061':['0.55','0.98','0.01','394']}
    for art in pub.findall('PubmedArticle'):
        pid=art.findtext('MedlineCitation/PMID')
        assert ids.pop(pid) in clean(art.find('.//Article'))
        abstract=clean(art.find('.//Abstract'))
        assert all(t in abstract for t in tokens[pid]),pid
        changes={t.get('RefType') for t in art.iter('CommentsCorrections')}
        print('REPORT',pid,sorted(changes))
        assert not changes.intersection({'ErratumIn','RetractionIn','ExpressionOfConcernIn','UpdateIn','CorrectedandRepublishedIn'}), 'Review new linked record'
    assert not ids
