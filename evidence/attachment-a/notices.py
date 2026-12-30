"""Independent reverse notice and grant checks through PubMed XML."""
from sources import ids, get, save
import xml.etree.ElementTree as ET
import json, hashlib
raw=get('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi',params=dict(db='pubmed',id=','.join(ids),retmode='xml')).content
print('XML',hashlib.sha256(raw).hexdigest())
rows=[]
for rec in ET.fromstring(raw).findall('PubmedArticle/MedlineCitation'):
    row=dict(pmid=rec.findtext("PMID"),grants=[x.text for x in rec.findall('.//GrantID')],
             types=[x.text for x in rec.findall('.//PublicationType')],
             links=[[x.get('RefType'),x.findtext('PMID')] for x in rec.findall('.//CommentsCorrections') if x.get('RefType')!='AssociatedDataset'])
    print("MED",json.dumps(row))
    rows.append(row)
save('med',rows)
assert set(x['pmid'] for x in rows)==set(ids)
