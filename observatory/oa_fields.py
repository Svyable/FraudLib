"""Paired OpenAlex groups, 2015–20 Medicine. No individual metadata."""
import hashlib, json, time, subprocess, concurrent.futures, pathlib, sys
scope='from_publication_date:2015-01-01,to_publication_date:2020-12-31,type:article,primary_topic.field.id:27'
def fetch(country):
 data={'country':country,'receipts':[]}
 group={}
 for kind in ('total','count'):
  query='https://api.openalex.org/works?filter='+scope+('' if country=='World' else ',institutions.country_code:'+country)+(',is_retracted:true' if kind=='count' else '')+'&group_by=primary_topic.subfield.id&per_page=100&include_pulled=true'
  b=subprocess.check_output(['curl','--retry','3','--max-time','40','-fsSL',query])
  x=json.loads(b)
  data['receipts'].append({'url':query,'sha256':hashlib.sha256(b).hexdigest(),'retrieved':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())})
  assert len(x['group_by'])<100 and sum(r['count'] for r in x['group_by'])==x['meta']['count']
  data[kind]=x['meta']['count']
  for r in x['group_by']:
   if kind=='total': group[r['key']]={'id':r['key'],'name':r['key_display_name'],'count':0}
   assert group[r['key']]['name']==r['key_display_name']
   group[r['key']][kind]=r['count']
 assert all(0<=r['count']<=r['total'] and r['total']>0 for r in group.values())
 data['fields']=list(group.values())
 print(country, data['total'],data['count'],len(group),[(a['name'],a['count'],a['total'],round(1e4*a['count']/a['total'],2)) for a in sorted([r for r in group.values() if r['total']>=1000],key=lambda r:r['count']/r['total'],reverse=True)[:3]],flush=True)
 return data
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(3) as pool:
  d=list(pool.map(fetch,['World','US','CA','AU','GB','IE','NZ','SG','ZA']))
 pathlib.Path(sys.argv[1]).write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
