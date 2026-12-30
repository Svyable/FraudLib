"""Public registry references and reciprocal PubMed links. No effect claims from keywords."""
import csv, gzip, json, re, time, hashlib
import xml.etree.ElementTree as ET
from collections import defaultdict, Counter
from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

def read(ids):
    client=requests.Session()
    client.mount('https://',HTTPAdapter(max_retries=Retry(total=4,backoff_factor=2,status_forcelist=[429,500,502,503,504])))
    for i in range(0,len(ids),80):
        r=client.get('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi',
            params={'db':'pubmed','retmode':'xml','id':','.join(ids[i:i+80])},timeout=70)
        r.raise_for_status()
        for article in ET.fromstring(r.content).findall('PubmedArticle'):
            cite=article.find('MedlineCitation')
            pid=cite.findtext('PMID')
            a=cite.find('Article')
            title=''.join(a.find('ArticleTitle').itertext())
            content=' '.join(a.itertext())
            year=a.findtext('Journal/JournalIssue/PubDate/Year') or (a.findtext('Journal/JournalIssue/PubDate/MedlineDate') or '')[:4]
            types=[p.text for p in a.findall('PublicationTypeList/PublicationType')]
            tags=''
            if re.search(r'\bfollow[ -]?up\b|long[ -]?term|\bupdated\b|\bfinal (results|analysis)',title,re.I):
                tags+='F'
            if re.search(r'\bpost[ -]?hoc|secondary analys|subgroup|reanalys|exploratory|biomarker|correlative',title,re.I):
                tags+='S'
            if re.search(r'quality of life|patient.reported|toxicit|adverse event|late effects',title,re.I):
                tags+='Q'
            if any(t in types for t in ('Retracted Publication','Retraction of Publication','Published Erratum','Expression of Concern')):
                tags+='N'
            yield pid,{'year':year,'tags':tags,'ids':sorted(set(re.findall(r'\bNCT\d{8}\b',content))),
                       'hash':hashlib.sha256(ET.tostring(cite)).hexdigest()}
        time.sleep(.45)

def main():
    with gzip.open('trials.json.gz','rt') as f:
        trials=json.load(f)
    with open('docs/trial-risk.csv') as f:
        roster={x['nct'] for x in csv.DictReader(f)}
    refs=defaultdict(dict)
    for n,s in trials.items():
        if n not in roster:
            continue
        for x in s['protocolSection'].get('referencesModule',{}).get('references',[]):
            if x.get('type') in ('RESULT','DERIVED') and str(x.get('pmid','')).isdigit():
                refs[n][x['pmid']]=x['type'][0]
    ids=sorted({k for d in refs.values() for k in d})
    print('INPUT',len(roster.intersection(trials)),len(refs),len(ids))
    papers=dict(read(ids))
    counts=Counter()
    for n,d in sorted(refs.items()):
        pairs=sorted([p for p in d if p in papers and n in papers[p]['ids'] and papers[p]['year'].isdigit()])
        counts['matched']+=bool(pairs)
        counts['multi']+=len(pairs)>=2
        counts['links']+=len(pairs)
        if len(pairs)<2:
            continue
        first=min(papers[p]['year'] for p in pairs)
        later=[p for p in pairs if papers[p]['year']>first]
        counts['later']+=bool(later)
        for tag in 'FSQN':
            counts[tag]+=any(tag in papers[p]['tags'] for p in later)
        if any(papers[p]['tags'] for p in later):
            print('MAP',n,','.join(p+':'+papers[p]['year']+':'+d[p]+papers[p]['tags'] for p in pairs))
    print('COUNTS',len(papers),dict(counts))
    Path('longitudinal.json').write_text(json.dumps({'links':refs,'papers':papers},sort_keys=True))

if __name__=='__main__':
    main()
