"""Full table-level coverage. Mixed or missing cues stay visible. No cell verdicts."""
from collections import Counter
from pathlib import Path
import hashlib, json, sys
from semantics import packed, read, hints, ET, text
from sem import COUNT
from collect import REFRESH

def extract():
    out={}
    for rec in read('sample'):
        if rec[1]!='ok' or not rec[4]:continue
        p,_,doi,digest,tables=rec
        xml=Path('xml',p+('.recheck.xml' if p in REFRESH else '.xml')).read_bytes()
        if p in REFRESH:
            doc=ET.fromstring(xml)
            assert text(doc.find('.//article-id[@pub-id-type="doi"]'))==doi
            assert [(x[0],x[1]) for x in tables]==[(1,0)]
            t=doc.findall('./body//table-wrap')[1]
            assert text(t.find('label'))=='Table 2' and 'Simulations details' in text(t.find('caption'))
            digest=REFRESH[p]
        if hashlib.sha256(xml).hexdigest()!=digest:raise ValueError(p)
        nodes=ET.fromstring(xml).findall('./body//table-wrap')
        entries=[]
        for j,*_ in tables:
            t=nodes[j]
            fields=[text(t.find(q)) for q in ['caption','table-wrap-foot']]
            fields.append(' '.join(text(c) for tr in t.findall('.//thead/tr') for c in tr))
            # Do not infer a shared unit from a stub, the response or adjacent rows.
            cues=[sorted(hints(s)) for s in fields]
            ns=sorted({int(n.replace(',','')) for s in fields[:2] for n in COUNT.findall(s)})
            entries.append([j,text(t.find('label'))[:35],cues,ns])
        out[p]=entries
    return out

def build(data):
    rows=[]
    for rec in read('sample'):
        if rec[1]!='ok' or not rec[4]:continue
        p,_,doi,digest,tables=rec
        for (j,pairs,*_), (index,tab,fields,ns) in zip(tables,data[p],strict=True):
            assert j==index and len(fields)==3
            cues=set().union(*fields)
            units=sorted(cues & {'count','proportion','timeAverage','continuous'})
            spreads=sorted(cues & {'sd','sem','se','other'})
            rows.append(dict(pmc=p,doi=doi,sourceHash=REFRESH.get(p,digest),version='rechecked' if p in REFRESH else 'original',index=j,table=tab,pairs=pairs,quantities=units,
                spreads=spreads,caption=fields[0],note=fields[1],headers=fields[2],replicates=ns))
    assert len(data)==1580 and len(rows)==len({(r['pmc'],r['index']) for r in rows})==2990
    assert sum(r['pairs']>0 for r in rows)==526 and sum(r['pairs'] for r in rows)==23076
    print('2,990 table summaries in 1,580 versions. Overlapping cues',
          Counter(k for r in rows for k in r['quantities']+r['spreads']))
    print('Single replication number',sum(len(r['replicates'])==1 for r in rows))
    return rows

if __name__=='__main__':
    if '--freeze' in sys.argv:
        data=extract()
        build(data)
        Path('inventory.b64').write_bytes(packed(data))
    frozen=read('inventory')
    if '--xml' in sys.argv:assert frozen==extract()
    rows=build(frozen)
    if '--build' in sys.argv:
        Path('../../../docs/table-cues.json').write_text(json.dumps(rows,separators=(',',':'),ensure_ascii=False))
