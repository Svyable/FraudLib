"""Crossref / Retraction Watch. Keep only public bibliographic identifiers and journal, year and discipline facets."""
import argparse,csv,hashlib,io,json,re,subprocess,time,datetime
from pathlib import Path
HEAD='https://gitlab.com/api/v4/projects/crossref%2Fretraction-watch-data/repository/commits?per_page=1'
BASE='https://gitlab.com/crossref/retraction-watch-data/-/'
def get(url):
    return subprocess.check_output(['curl','-fsSL','--retry','2','--max-time','120','--max-filesize','220000000','--proto','=https','--proto-redir','=https',url])
def terms(x):return list(dict.fromkeys(z.strip() for z in x.split(';') if z.strip()))
def doi(x):
    s=re.sub(r'^(?:https?://(?:dx\.)?doi.org/|doi:\s*)','',x.lower().strip())
    return s if re.fullmatch(r'10\.\d{4,9}/\S+',s) else ''
def pmid(x):return str(int(x)) if x.isdigit() and int(x)>0 else ''
def parse(raw):
    rows=[];seen=set()
    for x in csv.DictReader(io.TextIOWrapper(io.BytesIO(raw),encoding='utf-8-sig',newline='')):
        k=int(x['Record ID'])
        if k<=0 or k in seen:raise ValueError('record ID collision')
        seen.add(k)
        fields=[s.removeprefix('(HSC) ') for s in terms(x['Subject']) if s.startswith('(HSC) ')]
        subjects=terms(x['Subject'])
        paper_year=x['OriginalPaperDate'].split(' ')[0].split('/')[-1]
        year=int(paper_year) if re.fullmatch(r'(18|19|20)\d{2}',paper_year) else None
        if 'Date of Article and/or Notice Unknown' in x['Reason']:
            year=None
        groups=sorted(set(s.partition(')')[0][1:] for s in subjects if s.startswith('(')))
        date=datetime.datetime.strptime(x['RetractionDate'].split()[0],'%m/%d/%Y').date().isoformat()
        rows.append([k,doi(x['OriginalPaperDOI']),pmid(x['OriginalPaperPubMedID']),
                     doi(x['RetractionDOI']),pmid(x['RetractionPubMedID']),x['RetractionNature'],
                     date,terms(x['Country']),[re.sub(r'^\([A-Z]+\)\s*','',s) for s in subjects],
                     terms(x['Reason']),x['Journal'].strip(),year,x['Publisher'].strip(),groups,fields])
    return sorted(rows,reverse=True),len(seen)
def collect():
    head=json.loads(get(HEAD))[0]
    revision=head['id']
    if not re.fullmatch('[a-f0-9]{40}',revision):raise ValueError('revision')
    url=BASE+'raw/'+revision+'/retraction_watch.csv'
    try:raw=get(url)
    except subprocess.CalledProcessError:
        url='https://gitlab.com/api/v4/projects/crossref%2Fretraction-watch-data/repository/files/retraction_watch.csv/raw?ref='+revision
        raw=get(url)
    rows,n=parse(raw)
    if len(rows)!=n or n<70000:raise ValueError('source incomplete')
    return dict(source='Crossref / Retraction Watch',url=url,revision=revision,asOf=head['created_at'],
                sha256=hashlib.sha256(raw).hexdigest(),allRecords=n,rows=rows)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',required=True,type=Path);ap.add_argument('--public',action='store_true')
    o=ap.parse_args();z=collect()
    with o.out.open('w',encoding='utf-8') as out:
        json.dump(z,out,ensure_ascii=False,separators=(',',':'))
    print('All notice rows',len(z['rows']),z['revision'])
