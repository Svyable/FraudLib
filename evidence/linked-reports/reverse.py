"""Read the opposite direction of PubMed notice links, keeping unresolved references."""
import json
import sys
from pathlib import Path
from index import papers

meta=json.loads(Path(sys.argv[1] if len(sys.argv)>1 else 'docs/reports/metadata.json').read_text())
orig={p for p,r in meta.items() if r[3]}
targets={q for p in orig for t,q in meta[p][3] if q}
links={}
refs={}
for p,c in papers(sorted(orig|targets)):
    if p=='27458945':
        text=' '.join(''.join(x.itertext()) for x in c.iter('AbstractText'))
        print('QUALITY', '11.9' in text and '4.8-19.0' in text, '9.6' in text and '3.6-15.6' in text)
    if p in targets:
        links[p]=sorted([[x.get('RefType'),x.findtext('PMID','')] for x in c.iter('CommentsCorrections')
                         if x.findtext('PMID','') in orig])
    if p in orig:
        missing=[x.findtext('RefSource','') for x in c.iter('CommentsCorrections')
                 if not x.findtext('PMID','') and [x.get('RefType'),''] in meta[p][3]]
        if missing:
            refs[p]=missing
result=json.dumps(dict(backlinks=links,unresolved=refs),ensure_ascii=False,sort_keys=True,separators=(',',':'))
Path('links.json').write_text(result+'\n')
print('RESOLVED',len(links),'UNRESOLVED',len(refs))
