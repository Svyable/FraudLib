"""Join the two implementations, hand transcriptions and exact integer examples."""
import json
import re
import sys
from pathlib import Path

import benchmark
import pool
import paired
import replica

HERE = Path(__file__).resolve().parent
DOCS = HERE.parents[1]/'docs'/'citation-audit'


def match_lean(name, scores):
    src = (HERE/'Influence.lean').read_text()
    vector = src.split('def '+name+'Scores : List Int :=')[1].split(']')[0]
    assert scores == list(map(int,re.findall(r'-?\d+',vector))), name


def check(case, data, key):
    for field in ['rr','lo','hi','p']:
        assert abs(case[key][field]-data[field])<1e-12,field
    assert abs(case['q']-data['q'])<1e-12
    if key=='random':
        assert abs(case['tau2']-data['tau2'])<1e-12


def report():
    pool.test()
    main = pool.build()
    other = replica.build()
    replica.check(other)
    assert {r['row']:pool.cells(r) for r in main['rows']}==replica.F4
    for name,omitted in replica.OMIT.items():
        case = next(c for c in main['cases'] if c['drop']==list(omitted))
        check(case,other['f4'][name],'random')
        check(case,other['f9'][name],'fixed')
        general = pool.pool([r for r in main['rows'] if r['region']=='general' and r['row'] not in omitted])
        check(general,other['general'][name],'fixed')
    check(main['regional'],other['regional']['all'],'fixed')
    for name,case in zip(('fig4','fig4Reduced'),main['cases']):
        match_lean(name,case['direction']['scores'])
    history = benchmark.build()
    for name in ['all','retained','excluded']:
        rows = [r for r in history['rows'] if name=='all' or r['group']==name]
        result = pool.reversal([r['ref'] for r in rows],
            [(r['hes_events'],r['hes_n'],r['control_events'],r['control_n']) for r in rows])
        match_lean(name,result['scores'])
        history['scenarios'][name]['mh_minimum']=result['minimum']
    return dict(current=main,history=history,paired=paired.build())


def stable(data):
    if isinstance(data,float):
        return round(data,10)
    if isinstance(data,dict):
        return {k:stable(v) for k,v in data.items()}
    if isinstance(data,(list,tuple)):
        return list(map(stable,data))
    return data


if __name__=='__main__':
    path = DOCS/'results.json'
    results = stable(report())
    if '--write' in sys.argv:
        path.write_text(json.dumps(results,allow_nan=False,separators=(',',':'))+'\n')
    assert json.loads(path.read_text())==results
    print('19 scenario replays, 72 paired endpoint comparisons, 127 nonempty subsets and five Lean vectors checked.')
