"""Check the external hypotheses of CMS.trial_union without printing personal details."""
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlparse,parse_qs

def require(ok, error):
    if not ok:
        raise ValueError(error)

def read_panel(path):
    raw=path.read_bytes()
    print(hashlib.sha256(raw).hexdigest(),path.name)
    result={}
    for row in json.loads(raw)['rows']:
        u=urlparse(row['url'])
        require((u.scheme,u.netloc)==('https','openpaymentsdata.cms.gov'),'unexpected source')
        m=re.fullmatch('/api/1/datastore/query/([0-9a-f-]+)/0',u.path)
        require(m is not None and row.get('dataset',m[1])==m[1],'wrong dataset')
        q=parse_qs(u.query)
        require(q['conditions[0][property]']==['record_id'] and q['conditions[0][value]']==[row['id']], 'record mismatch')
        key=(m[1],int(row['id']))
        require(key not in result,'nonunique panel')
        require(type(row['cents']) is int and row['cents']>=0,'expected whole nonnegative cents')
        result[key]=row
    return result

def verify(root):
    a=read_panel(root/'cms.json')
    b=read_panel(root/'case-study.json')
    common={k:a[k]['cents'] for k in a.keys() & b.keys()}
    require(common=={('fdc3c773-018a-412c-8a81-d7b8a13a037b',933760271):1198500,
                     ('ec9521bf-9d97-4603-814c-f4132d34bc4f',1014037305):118200},'overlap differs')
    require(all(b[k]['cents']==v for k,v in common.items()),'two values for the same key')
    total=lambda panel:sum(row['cents'] for row in panel.values())
    require((len(a),total(a))==(1029,61994270+5218141+851918945),'first panel changed')
    require((len(b),total(b))==(966,993437444),'trial panel changed')
    require((len(a|b),total(a|b))==(1993,1911252100),'union differs')
    require(all(1<=len(v['npis'])==len(set(v['npis']))<=2 for v in a.values()),'link count mismatch')
    require(sorted((k[1],v['cents']) for k,v in a.items() if len(v['npis'])==2)==
            [(845335481,51888040),(952243775,31525735)],'duplicate links changed')
    print('Two shared keys, 1316700 cents. Union of 1993 records, 1911252100 cents.')
    print('Two repeated investigator links within the first panel, 83413775 cents.')

if __name__=='__main__':
    verify(Path(sys.argv[1]))
