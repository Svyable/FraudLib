"""Extend the nine baseline institutional windows by a preset article threshold."""
import pathlib,json,subprocess,hashlib,collections,time,concurrent.futures,sys
from pathlib import Path
root=Path(__file__).resolve().parent
cache=root/'cache'
cache.mkdir(exist_ok=True)
def fetch(t):
    name,url=t
    path=cache/(name+'.json')
    if path.exists():
        data=json.loads(path.read_bytes())
        assert data['url']==url
        return data['rows']
    raw=subprocess.check_output(['curl','--max-time','60','-sfSL','--retry','2',url])
    data=json.loads(raw)
    rows=data['group_by'] if name.startswith('geo') else data['results']
    assert rows is not None
    if name.startswith('geo'):
        assert data['meta']['count']==countries[name[3:]], (name,data['meta']['count'],countries[name[3:]])
        assert len(rows)==data['meta']['groups_count']<=200
        assert sorted((r['count'] for r in rows),reverse=True)==[r['count'] for r in rows]
    else:assert len(rows)==data['meta']['count']<=100
    out=dict(url=url,sha256=hashlib.sha256(raw).hexdigest(),captured=time.strftime('%FT%TZ',time.gmtime()),metaCount=data['meta']['count'],rows=rows)
    path.write_text(json.dumps(out,ensure_ascii=False))
    print(name,len(rows),flush=True)
    return rows
def batch(items):
    with concurrent.futures.ThreadPoolExecutor(3) as pool:return list(pool.map(fetch,items))
if __name__=="__main__":
    src=Path(sys.argv[1])
    base=json.loads((src/'schools.json').read_bytes())
    countries={x['country']:x['total'] for x in json.loads(Path(sys.argv[2]).read_bytes())['countries']}
    codes=sorted(k for k,v in countries.items() if v>=500 and k not in 'US GB CA AU NZ SG ZA IE'.split())
    url='https://api.openalex.org/works?filter=from_publication_date:2015-01-01,to_publication_date:2020-12-31,type:article,primary_topic.field.id:27,institutions.country_code:'
    groups=batch([('geo'+k,url+k+'&group_by=institutions.id&per_page=200&include_pulled=true') for k in codes])
    ids=sorted({x['key'].split('/')[-1] for g in groups for x in g if x['count']>=500 and x['key'].startswith('https://openalex.org/I')})
    print('ids',len(ids),flush=True)
    meta=batch([('inst'+str(i),'https://api.openalex.org/institutions?filter=openalex_id:'+'%7C'.join(ids[i:i+80])+'&per_page=100&select=id,display_name,country_code,type,ror') for i in range(0,len(ids),80)])
    lookup={x['id']:x for g in meta for x in g}
    unknown=set(ids)-{k.split('/')[-1] for k in lookup}
    assert not unknown,unknown
    result={x['id']:x for x in base['schools']}
    cross=collections.defaultdict(list)
    for j,w in enumerate(base['works']):
        for k in w[3]:cross[k].append(j)
    for c,rs in zip(codes,groups):
        for r in rs:
            if r['count']<500:continue
            m=lookup.get(r['key'])
            if not m or m['country_code']!=c or m['type']!='education':continue
            k=m['id'].split('/')[-1]
            x=dict(name=m['display_name'],group=c,id=k,ror=m['ror'],total=r['count'],count=len(cross[k]),works=cross[k],sample=c)
            if k in result:
                assert result[k]['total']==x['total'] and result[k]['works']==x['works']
            else:result[k]=x
    print('countries queried',len(codes)+8,'entities',len(result),'with flags',sum(bool(z['count'])for z in result.values()),'countries represented',len({x['group'] for x in result.values()}),'missing',len(unknown))
    (root/'expanded.json').write_text(json.dumps(list(result.values()),ensure_ascii=False))
