import json
from collections import Counter
from lxml import etree as ET
from screen import catalog, classify, token, timing, screen_one, FRAMES, SUMMARY, digest, DIGEST, WATCH, QUERY

def record(i,nature='Retraction',doi='10.1234/a',pmid='10'):
    return {'Record ID':str(i),'OriginalPaperDOI':doi,'OriginalPaperPubMedID':pmid,
            'RetractionDOI':'10.1234/r'+str(i),'RetractionPubMedID':str(i+100),
            'RetractionNature':nature,'RetractionDate':'3/19/2024 0:00'}

def demo():
    return ET.fromstring(b"""<article><front><article-meta>
    <pub-date pub-type="epub"><year>2024</year><month>4</month><day>18</day></pub-date>
    <history>
    <date date-type="received"><year>2023</year><month>3</month><day>18</day></date>
    <date date-type="accepted"><year>2024</year><month>4</month><day>10</day></date>
    </history></article-meta></front><body>
    <p>Retracted <xref ref-type="bibr" rid="r1 r2">1, 2</xref></p>
    <table-wrap><table><tr><td><xref ref-type="bibr" rid="r1">1</xref></td></tr></table></table-wrap>
    </body><back><ref-list>
    <ref id="r1"><pub-id pub-id-type="doi">https://doi.org/10.1234/A</pub-id>
      <pub-id pub-id-type="pmid">10</pub-id></ref>
    <ref id="r2"><pub-id pub-id-type="doi">10.1234/r1</pub-id></ref>
    <ref id="r3"><pub-id pub-id-type="pmid">10</pub-id></ref>
    <ref>no identifier</ref>
    </ref-list></back></article>""")

def fixtures():
    assert token('pmid','0') is None and token('doi','unavailable') is None
    a = record(1)
    db = catalog([a])
    for keys,status in [(['d:10.1234/a'],'matched'),(['p:10'],'matched'),
                        (['p:11','d:10.1234/a'],'ambiguous'),(['p:101'],'notice'),
                        (['p:10','p:12'],'ambiguous'),(['p:10','d:10.1234/r1'],'ambiguous'),
                        (['p:500'],'unmatched'),([], 'no_id')]:
        assert classify(set(keys),db)[0]==status
    for nature in ['Correction','Expression of concern','Reinstatement']:
        other = record(2,nature,pmid='0')
        assert classify({'d:10.1234/a'},catalog([other]))[0]=='other_status'
        assert classify({'p:10'},catalog([a,other]))[0]=='ambiguous'
    tree = demo()
    results = list(screen_one(tree,db))
    assert [x[0] for x in results]==['matched','notice','matched','no_id']
    assert results[0][1]==dict(rid='r1',record='1',date='during_review',identifiers=2,location='table',cue=True)
    assert results[2][1]['location']=='unlinked' and not results[2][1]['cue']
    for day,label in [('4/19/2024','later'),('4/18/2024','same_day'),('4/11/2024','after_acceptance'),
                      ('1/1/2023','before_receipt'),('4/10/2024','earlier_other'),('','unknown')]:
        assert timing(tree,day)==label
    tree.find('front/article-meta/pub-date/day').text='0'
    assert timing(tree,'1/1/2023')=='unknown'

def snapshot():
    report = json.loads(SUMMARY.read_text())
    assert report['watch_sha256']==DIGEST and report['watch']==WATCH and report['query']==QUERY
    ids = set()
    for key,frame in FRAMES.items():
        group = report[key]
        assert group['frame_sha256']==[digest(p) for p in frame]
        lines = [line for path in frame for line in path.read_text().splitlines()]
        local = {line.split()[0] for line in lines}
        assert not ids & local and len(local)==len(lines)
        ids |= local
        c = Counter(group['totals'])
        assert c['articles']+c['missing']==len(local)
        assert sum(c[x] for x in ['matched','notice','ambiguous','no_id','unmatched','other_status'])==c['references']
        assert sum(group['dates'].values())==sum(group['locations'].values())==c['matched']
        assert {k:sum(v.values()) for k,v in group['breakdown'].items()}==group['locations']
        assert sum((Counter(x) for x in group['breakdown'].values()),Counter())==group['dates']
        assert c['papers']<=c['pairs']<=c['matched'] and c['targets']<=c['pairs']
        assert max(c['dual'],c['local_cue'])<=c['matched']
    assert len(ids)==4050
    methods = json.loads((SUMMARY.parent/'methods.json').read_text())
    assert len(set(r['url'] for r in methods))==len(methods)==15
    assert all(r['url'].startswith('https://') for r in methods)

if __name__=='__main__':
    fixtures()
    snapshot()
    print('Citation status, timing, context, attribution and manifest checks passed.')
