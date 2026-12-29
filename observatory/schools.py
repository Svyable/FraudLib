"""Institution and article crosswalk. Cache only projected public bibliographic metadata."""
import hashlib,sys,json,pathlib,collections,subprocess,time,concurrent.futures
from oa_fields import scope
def fetch(url,fn,project):
    if fn.exists():
        old=json.loads(fn.read_text())
        if old['url']==url:return old['extract']
    b=subprocess.check_output(['curl','-sfSL','--max-time','90','--retry','2',url])
    v=project(json.loads(b))
    fn.write_text(json.dumps(dict(url=url,sha256=hashlib.sha256(b).hexdigest(),retrieved=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),extract=v),ensure_ascii=False))
    print(fn,flush=True)
    return v
def project(p):
    out=[]
    for w in p['results']:
        inst=sorted({x['id'].split('/')[-1] for a in w['authorships'] for x in a['institutions'] if x.get('id')})
        out.append([w['id'].split('/')[-1],(w.get('doi') or '').removeprefix('https://doi.org/'),w['primary_topic']['subfield']['id'].split('/')[-1],inst])
    return [p['meta']['count'],out]
def get(base):
    base.mkdir(parents=True,exist_ok=True)
    def batch(t):
        k,u,p=t
        return fetch(u,base/(str(k)+'.json'),p)
    def collect(ts):
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            return list(pool.map(batch,ts))
    def url(where,extra):
        return 'https://api.openalex.org/works?filter='+scope+where+extra
    def page(i):
        return ('work'+str(i),url(',is_retracted:true','&select=id,doi,authorships,primary_topic&per_page=200&include_pulled=true&page='+str(i)),project)
    n,_=batch(page(1))
    codes='US CA AU GB NZ IE ZA SG World'.split()
    group=collect([('base'+k,url('' if k=='World' else ',institutions.country_code:'+k,'&group_by=institutions.id&per_page=200&include_pulled=true'),lambda x:x['group_by']) for k in codes])
    pages=collect([page(i) for i in range(1,(n+199)//200+1)])
    assert all(a==n for a,b in pages)
    papers=[x for _,p in pages for x in p]
    assert len(papers)==len(set(p[0] for p in papers))==n
    inst=sorted(set(x['key'].split('/')[-1] for g in group for x in g if x['key'].startswith('https://openalex.org/I')))
    info=collect([('inst'+str(i),'https://api.openalex.org/institutions?filter=openalex_id:'+'%7C'.join(inst[i:i+80])+'&per_page=100&select=id,display_name,country_code,type,ror',lambda o:o['results']) for i in range(0,len(inst),80)])
    lookup={x['id']:x for g in info for x in g}
    cross=collections.defaultdict(list)
    for j,p in enumerate(papers):
        for k in p[3]:cross[k].append(j)
    result={}
    for country,rows in zip(codes,group):
        for row in rows:
            meta=lookup.get(row['key'])
            if not meta or meta['type']!='education' or (country!='World' and meta['country_code']!=country):continue
            k=meta['id'].split('/')[-1]
            if k in result: assert result[k]['total']==row['count']
            result[k]=dict(name=meta['display_name'],group=meta['country_code'],id=k,ror=meta['ror'],total=row['count'],count=len(cross[k]),works=cross[k],sample=country)
    json.dump(dict(works=papers,schools=list(result.values())),open(base.parent/'schools.json','w'),ensure_ascii=False)
    print('Schools',len(result),'of',len(lookup),'vs',len(inst))
if __name__=='__main__': get(pathlib.Path(sys.argv[1]))
