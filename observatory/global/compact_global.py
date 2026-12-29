"""Reversible packing for transport. Store each subfield name exactly once."""
from pathlib import Path
import json


def pack(data):
    lookup = {f['id']:i for i,f in enumerate(data['world']['fields'])}
    def rec(obj):
        return dict(obj,fields=[[lookup[f['id']],f['total'],f['count']] for f in obj['fields']])
    return dict(data,countries=[rec(c) for c in data['countries']],unknown=rec(data['unknown']))


def unpack(data):
    lookup = data['world']['fields']
    def rec(obj):
        return dict(obj,fields=[dict(lookup[i],total=n,count=k) for i,n,k in obj['fields']])
    return dict(data,countries=[rec(c) for c in data['countries']],unknown=rec(data['unknown']))


if __name__=='__main__':
    source=json.loads(Path('global.json').read_text())
    compact=pack(source)
    if unpack(compact)!=source:
        raise ValueError('lossy conversion')
    Path('global.small.json').write_text(json.dumps(compact,ensure_ascii=False,separators=(',',':'))+'\n')
