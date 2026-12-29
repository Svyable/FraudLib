"""Journal labels for NIH and UKRI publications, requiring concordant PMID and DOI."""
import datetime,hashlib,subprocess,time,json
from xml.etree import ElementTree as ET

def parse(data, expected):
    result={}
    seen=set()
    for article in ET.fromstring(data).findall('PubmedArticle'):
        pid=article.findtext('MedlineCitation/PMID')
        if pid in seen or pid not in expected:
            raise ValueError('unexpected PMID')
        seen.add(pid)
        ids={str(z.text).lower().strip() for z in article.findall(
            'PubmedData/ArticleIdList/ArticleId[@IdType="doi"]')}
        if ids!={expected[pid]}:
            continue
        j=article.find('MedlineCitation/Article/Journal')
        if j is None or not j.findtext('Title'):
            continue
        year=j.findtext('JournalIssue/PubDate/Year','')
        result[pid]=dict(journal=j.findtext('Title').strip(),year=int(year) if year.isdigit() else None,
                         issn=j.findtext('ISSN','').strip())
    return result

def enrich(grants, frozen=None):
    pairs={p['pmid']:p['doi'] for g in grants for p in g['papers'] if p.get('pmid')}
    if not pairs or not all(str(k).isdigit() for k in pairs):
        raise ValueError('missing identifiers')
    records={}; receipts=[]
    if frozen:
        for pid,doi in pairs.items():
            r=frozen['papers'].get(doi)
            if r and r['pmid']==pid:
                records[pid]=dict(journal=r['journal'],year=int(r['year']) if r['year'].isdigit() else None,issn=r['issn'])
        receipts=[dict(url=r['url'],sha256=r['sha256'],utc=r['time']) for r in frozen['receipts']]
    else:
        ids=sorted(pairs)
        for start in range(0,len(ids),80):
            batch=ids[start:start+80]
            url='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&retmode=xml&id='+','.join(batch)
            time.sleep(.7)
            data=subprocess.check_output(['curl','-q','--max-time','35','--retry','1',
                  '--max-filesize','24000000','-fsS',url], timeout=82)
            records.update(parse(data,{pid:pairs[pid] for pid in batch}))
            receipts.append(dict(url=url,sha256=hashlib.sha256(data).hexdigest(),
                utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
    if len(records)<.85*len(pairs):
        raise ValueError('insufficient metadata coverage')
    for g in grants:
        for paper in g['papers']:
            pid=paper.get('pmid')
            if pid in records and pairs[pid]==paper['doi']:
                paper.update(records[pid])
    return receipts

if __name__=='__main__':
    import sys
    from pathlib import Path
    dest=Path(sys.argv[1])
    doc=json.loads(dest.read_bytes())
    doc['receipts'].extend(enrich(doc['grants']))
    dest.write_text(json.dumps(doc,ensure_ascii=False))
