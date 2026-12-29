"""CIHR open fiscal-year grant rows × explicit PubMed GrantList references.
Standard Python 3.10+ and curl. See README.md for constraints and coverage.
"""
import argparse, collections, datetime, decimal, hashlib, io, json, os, re
import subprocess, time, urllib.parse, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

CAT='https://open.canada.ca/data/api/3/action/package_show?id=49edb1d7-5cb4-4fa7-897c-515d1aad5da3'
PUB='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
SEARCH=PUB+'esearch.fcgi?'+urllib.parse.urlencode(dict(db='pubmed',term='"Canadian Institutes of Health Research"[gr]',retmax=2000,retmode='json'))
FETCH=PUB+'efetch.fcgi?db=pubmed&retmode=xml&id='
CONTROLS=['39846741','40232800']
X='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
def require(ok,why):
    if not ok:
        raise ValueError(why)
def safe(value):
    return ' '.join(str(value or '').split())
def one(elt):
    return safe(''.join(elt.itertext())) if elt is not None else ''
def iso(v):
    return datetime.date.fromisoformat(v).isoformat()
def requested_cents(v):
    x=decimal.Decimal(v)
    require(x.is_finite() and x>0 and x*100==int(x*100),'invalid positive CAD award')
    return format(x,'.2f')
def utc(ts):
    return datetime.datetime.fromtimestamp(ts,datetime.timezone.utc).isoformat(timespec='seconds')
class Session:
    def __init__(self,cache=None):
        self.receipts=[]
        self.cache=cache
        self.deadline=time.monotonic()+235
    def get(self,url,key):
        temp=self.cache/key if self.cache else None
        if temp:
            b=temp.read_bytes()
            retrieved=temp.stat().st_mtime
        else:
            if url.startswith(PUB):
                time.sleep(.6)
            budget=self.deadline-time.monotonic()
            require(budget>1,'collection time budget exceeded')
            b=subprocess.check_output(['curl','-fsSL','--proto','=https','--max-time','45','--retry','2','--max-filesize','40000000',url],timeout=budget)
            retrieved=time.time()
        self.receipts.append(dict(url=url,sha256=hashlib.sha256(b).hexdigest(),utc=utc(retrieved),bytes=len(b)))
        return b

def newest(catalog):
    choice=[]
    for item in catalog['result']['resources']:
        m=re.fullmatch(r'CIHR Investments (20\d\d)-(\d\d)',item['name'])
        if m and (int(m[1])+1)%100==int(m[2]):
            choice.append((m[1]+m[2],item['url']))
    require(choice,'no completed annual investment file')
    year,url=max(choice)
    require(url.startswith('https://open.canada.ca/data/') and url.endswith('.xlsx'),'unexpected CIHR source')
    return year,url

def worksheet(b):
    """Limited Open XML reader. Reject changed formats rather than guessing column identities."""
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        require(sum(i.file_size for i in z.infolist())<250_000_000,'unexpected workbook size')
        root=ET.fromstring(z.read('xl/workbook.xml'))
        require(root.find(f'{X}sheets/{X}sheet').get('name')=='G&A_S&B','unexpected grant tab')
        shared=[one(i) for i in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        with z.open('xl/worksheets/sheet1.xml') as sheet:
            for _,element in ET.iterparse(sheet):
                if element.tag!=X+'row':
                    continue
                row={}
                for c in element.findall(X+'c'):
                    col=re.match('[A-Z]+',c.get('r'))[0]
                    value=c.findtext(X+'v','')
                    if c.get('t')=='s' and value:
                        value=shared[int(value)]
                    row[col]=safe(value)
                i=int(element.get('r'))
                if i==1:
                    for col,label in dict(B='FiscalYear',C='FundingReferenceNumber',D='FamilyName',E='FirstName',F='MiddleName',G='InstitutionPaidNameEN',I='InstitutionPaidCode',J='ResearchInstitutionNameEN',L='ResearchInstitutionCode',M='ResearchInstitutionDepartment',O='ProgramNameEN',Q='ProgramCode',R='ProgramTypeEN',Y='FundingStartDate',Z='FundingEndDate',AC='TotalAmountAwarded',AF='PrimaryInstituteEN',AJ='ApplicationTitle').items():
                        require(row[col].split('_')[0]==label,'unexpected field '+col)
                else:
                    yield i,row
                element.clear()

def project(rows,year):
    candidates=collections.defaultdict(list)
    for line,r in rows:
        if not r.get('C'):
            continue
        require(r['B']==year and re.fullmatch(r'\d+_\d+',r['C']),'unexpected year or FRN')
        candidates[r['C'].split('_')[0]].append((line,r))
    grants={}
    for base,values in candidates.items():
        if len(values)!=1:
            continue
        line,r=values[0]
        if r['C']!=base+'_1' or r['R']!='Grant Program' or r['Q']!='PJT':
            continue
        if not all(r.get(k) for k in ['G','I','J','D','E','AJ','AC','Y','Z']) or r['I']!=r.get('L') or r['G']!=r['J']:
            continue
        if r['G'].lower().startswith('direct payment') or decimal.Decimal(r['AC'])<=0:
            continue
        first=iso(r['Y']);last=iso(r['Z'])
        require(first<=last,'reversed dates')
        person=safe(' '.join([r['E'],r.get('F',''),r['D']]))
        grants[base]=dict(id=r['C'],title=r['AJ'],amount=requested_cents(r['AC']),currency='CAD',org=r['G'],orgId=r['I'],start=first,end=last,unit=r.get('M',''),program=r['O'],institute=r.get('AF',''),row=line,people=[dict(id=r['C']+':npi',name=person,role='Nominated Principal Investigator')],papers=[])
    return grants

def references(s):
    # Require every term in a GrantID to have the explicit project programme prefix.
    codes=[]
    for token in re.split('[,;]',safe(s)):
        m=re.fullmatch(r'PJT[- ]?(\d{6})',token.strip().upper())
        if not m:
            return []
        codes.append(m[1])
    return sorted(set(codes))

def parse_papers(b,expected):
    seen=set();result=[]
    for x in ET.fromstring(b).findall('PubmedArticle'):
        p=x.findtext('MedlineCitation/PMID')
        require(p and p not in seen and p in expected,'unexpected PubMed identifier')
        seen.add(p)
        links={}
        for g in x.findall('MedlineCitation/Article/GrantList/Grant'):
            agency=safe(g.findtext('Agency'))
            if 'canadian institutes of health research' not in agency.lower():
                continue
            code=safe(g.findtext('GrantID'))
            for n in references(code):
                links[n]=code
        if not links:
            continue
        title=one(x.find('MedlineCitation/Article/ArticleTitle'))
        doilist={safe(z.text).lower() for z in x.findall('PubmedData/ArticleIdList/ArticleId[@IdType="doi"]') if z.text}
        if len(doilist)!=1 or not re.fullmatch(r'10\.\d{4,9}/\S+',next(iter(doilist))):
            continue
        j='MedlineCitation/Article/Journal/'
        year=safe(x.findtext(j+'JournalIssue/PubDate/Year'))
        result.append(dict(journal=safe(x.findtext(j+'Title')),issn=safe(x.findtext(j+'ISSN')),year=int(year) if year.isdigit() else None,pmid=p,doi=next(iter(doilist)),url='https://pubmed.ncbi.nlm.nih.gov/'+p+'/',title=title,links=links))
    require(seen==set(expected),'incomplete PubMed batch')
    return result

def attach(grants,papers,source):
    used=set()
    for p in papers:
        for key,tag in p['links'].items():
            if key in grants:
                g=grants[key]
                require((key,p['pmid']) not in used,'duplicate paper reference')
                used.add((key,p['pmid']))
                g['url']=source
                g['papers'].append(dict(journal=p.get('journal',''),year=p.get('year'),issn=p.get('issn',''),pmid=p['pmid'],doi=p['doi'],url=p['url'],title=p['title'],grantTag=tag))
    return sorted((x for x in grants.values() if x['papers']),key=lambda x:x['id'])

# Only previously reviewed discipline and lab labels may leave the private projection.
OPEN_UNITS={
    'Anatomy and Cell Biology',
    'Anesthesia',
    'Anesthesiology, Pharmacology and Therapeutics',
    'Biochemistry',
    'Biochemistry and Biomedical Sciences',
    'Biochemistry and Microbiology',
    'Biochemistry and Molecular Biology',
    'Biochemistry/Pediatrics',
    'Biology',
    'Biomedical Sciences',
    'Cancer Biology and Genetics',
    'Cell Biology',
    'Cell Biology and Anatomy',
    'Cellular and Molecular Biology',
    'Endocrinology and Metabolism',
    'Genetics and Genome Biology',
    'Human Genetics',
    'Human Kinetics',
    'Human Performance Laboratory',
    'Immunology',
    'Kinesiology and Health Sciences',
    'Mechanical and Industrial Engineering',
    'Medical Biophysics',
    'Medical Genetics',
    'Medical Microbiology and Immunology',
    'Medicine',
    'Medicine/Biochemistry',
    'Microbiology',
    'Microbiology and Immunology',
    'Molecular Biology and Biochemistry',
    'Molecular Genetics',
    'Molecular Medicine',
    'Molecular Oncology',
    'Molecular and Cellular Biology',
    'Mouse Imaging Centre',
    'Neurosciences and Mental Health',
    'Neurosurgery',
    'Obstetrics and Gynecology',
    'Pathology and Laboratory Medicine',
    'Pediatrics',
    'Pediatrics/Biochemistry',
    'Pharmaceutical Sciences',
    'Pharmacology and Therapeutics',
    'Pharmacology and Toxicology',
    'Physiology',
    'Physiology and Biophysics',
    'Physiology and Pathophysiology',
    'Psychiatry',
    'Radiology',
    'Regenerative Medicine',
    'School of Kinesiology',
    'Surgery',
    'Vaccine and Infectious Disease Organization',
    'Veterinary Microbiology',
    'Zoology',
}

def public(grants):
    # Names, investigator identifiers, unreviewed departments and free-text titles
    # stay local. The role key identifies a slot in one grant, never a person across grants.
    return [dict(g,title='CIHR Project Grant · '+(g['institute'] or g['id']),unit=g['unit'] if g['unit'] in OPEN_UNITS else '',people=[dict(id=g['id']+':npi',name='Investigator slot 1',role='Nominated Principal Investigator')],papers=[dict(p,title='PMID '+p['pmid']) for p in g['papers']]) for g in grants]

def refresh(limit=2000,cache=None):
    sess=Session(cache)
    year,url=newest(json.loads(sess.get(CAT,'catalogue.json')))
    grants=project(worksheet(sess.get(url,year+'.xlsx')),year)
    require(len(grants)>100,'incomplete CIHR worksheet')
    search=json.loads(sess.get(SEARCH,'search.json'))['esearchresult']
    ids=search['idlist'][:limit]
    require(len(set(ids))==len(ids)==limit and all(p.isdigit()for p in ids),'unexpected PMID selection')
    papers=[]
    for j in range(0,len(ids),100):
        batch=ids[j:j+100]
        papers+=parse_papers(sess.get(FETCH+','.join(batch),'xml%d.xml'%j),batch)
    control=[p for p in CONTROLS if p not in ids]
    if control:
        papers+=parse_papers(sess.get(FETCH+','.join(control),'check.xml'),control)
    attached=attach(grants,papers,url)
    require(len(attached)>0,'empty matched corpus')
    return dict(funder='CIHR',year=year,scope='Latest complete fiscal release. TotalAmountAwarded in nominal CAD over the full award including CIHR-administered partner funding. Subject to revision. Not article costs or personal receipts.',source=url,license='https://open.canada.ca/en/open-government-licence-canada',queried=len(ids)+len(control),candidates=len(grants),totalPubMedHits=int(search['count']),controls=CONTROLS,receipts=sess.receipts,grants=attached)
def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--out',type=Path,required=True)
    arg.add_argument('--public',action='store_true')
    arg.add_argument('--limit',choices=range(100,2001,100),type=int,default=2000)
    args=arg.parse_args()
    data=refresh(args.limit)
    if args.public:
        data['grants']=public(data['grants'])
    args.out.parent.mkdir(exist_ok=True,parents=True)
    temporary=args.out.with_suffix(args.out.suffix+'.new')
    temporary.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    os.replace(temporary,args.out)
    print('CIHR',data['year'],len(data['grants']),'unique grant references')
if __name__=='__main__':
    main()
