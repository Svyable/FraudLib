"""Check only within the same registry module, measurement and group."""
from collections import Counter
import gzip, json, re
from decimal import Decimal

def number(x):
    s = str(x).strip()
    if re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)', s):
        return Decimal(s)

def partitions(b):
    for m in b.get('measures', []):
        title = m.get('title','')
        if not re.match(r'^(Sex(?:/Gender|: Female, Male)?|Age, Categorical)$',title,re.I):
            continue
        if m.get('paramType') != 'COUNT_OF_PARTICIPANTS':
            continue
        for k in m.get('classes',[]):
            cats = k.get('categories',[])
            ds = k.get('denoms') or m.get('denoms') or b.get('denoms',[])
            for d in ds:
                if d.get('units','').lower() != 'participants':
                    continue
                for x in d.get('counts',[]):
                    g = x['groupId']
                    rows = [[number(y.get('value')) for y in c.get('measurements',[]) if y['groupId']==g] for c in cats]
                    if len(rows)>=2 and all(len(v)==1 and v[0] is not None for v in rows):
                        n = number(x.get('value'))
                        if n is not None and all(z==int(z) and z>=0 for z in [n,*[v[0] for v in rows]]):
                            yield title,g,int(n),[int(v[0]) for v in rows]

def risks(a):
    for g in a.get('eventGroups',[]):
        for kind in ('deaths','serious','other'):
            yield kind,g['id'],'overall',g.get(kind+'NumAffected'),g.get(kind+'NumAtRisk')
    for kind in ('serious','other'):
        for e in a.get(kind+'Events',[]):
            for s in e.get('stats',[]):
                yield kind,s['groupId'],e.get('term'),s.get('numAffected'),s.get('numAtRisk')

def analyses(o):
    for m in o.get('outcomeMeasures',[]):
        for x in m.get('analyses',[]):
            v,l,h,p = [number(x.get(k)) for k in ('paramValue','ciLowerLimit','ciUpperLimit','pValue')]
            if None in (v,l,h):
                continue
            kind = x.get('paramType','').lower()
            null = 1 if 'ratio' in kind and 'log' not in kind else 0 if 'difference' in kind else None
            reason = ''
            if h<l:
                reason = 'reversed'
            elif null is not None and (v<null<l or h<null<v):
                reason = 'opposite'
            elif not l<=v<=h:
                reason = 'outside'
            elif 'NON_INFERIORITY' in x.get('nonInferiorityType',''):
                pass
            elif null is not None and p is not None and number(x.get('ciPctValue'))==95 and not x.get('pValueComment'):
                if (l<null<h and p<Decimal('.04')) or ((l>null or h<null) and p>Decimal('.06')):
                    reason = 'threshold'
            yield reason,m,x

def main():
    counts = Counter()
    blocks=[]
    with gzip.open('trials.json.gz','rt') as f, gzip.open('tables.jsonl.gz','wt') as out:
        studies = json.load(f)
        for n,s in sorted(studies.items()):
            r = s.get('resultsSection',{})
            i = s['protocolSection']['identificationModule']
            grants = [x['id'] for x in i.get('secondaryIdInfos',[]) if 'NIH' in x.get('type','')]
            counts['trials']+=1
            counts['grant']+=bool(grants)
            row = dict(id=n,grants=grants,risk=[],partition=[],analysis=[])
            def note(reason,*details):
                counts[reason]+=1
                if counts[reason]<=10:
                    print('CHECK',reason,n,grants,*details)
            for k,g,t,a,b in risks(r.get('adverseEventsModule',{})):
                if None in (a,b):
                    continue
                row['risk'].append([k,g,t,a,b])
                if a>b:
                    note('over',k,g,t,a,b)
            for title,g,n0,values in partitions(r.get('baselineCharacteristicsModule',{})):
                row['partition'].append([title,g,n0,values])
                if sum(values)!=n0:
                    note('subtotal',title,g,n0,values)
            for reason,m,x in analyses(r.get('outcomeMeasuresModule',{})):
                row['analysis'].append([reason,m.get('type'),m.get('title'),x])
                if reason:
                    note(reason,m.get('type'),m.get('title','')[:65],*[x.get(k) for k in ('paramType','paramValue','ciLowerLimit','ciUpperLimit','pValue')])
            for k in ('risk','partition','analysis'):
                counts[k]+=len(row[k])
                counts[k+'_studies']+=bool(row[k])
            counts['both']+=bool(row['risk'] and row['partition'])
            if grants:
                for key in ('risk','partition','analysis'):
                    counts['linked_'+key]+=bool(row[key])
            out.write(json.dumps(row,separators=(',',':'))+'\n')
            blocks.append(n[3:]+str(int(bool(grants)))+str(int(bool(row['partition'])))+str(int(bool(row['risk']))))
    for j in range(0,len(blocks),80):
        print('CODES',''.join(blocks[j:j+80]))
    print('TOTALS',json.dumps(counts))

if __name__=='__main__':
    main()
