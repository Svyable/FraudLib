"""SNSF Data Portal. Project samples joined by the official grant number."""
import argparse
import csv
import datetime as dt
import email.utils
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
import re
import subprocess
import tempfile

BASE = 'https://data.snf.ch/'
FILES = ['grants', 'persons', 'output_data_scientific_publications']
LICENCE = 'https://creativecommons.org/licenses/by-sa/4.0/'
ATTR = ('Swiss National Science Foundation, SNSF Data Portal, Grants, Persons and '
        'Scientific Publications. FraudLib selected and joined the records. '
        'SNSF has neither confirmed nor validated these results. Swiss data © SNSF, CC BY-SA 4.0.')
# Explicitly reviewed labels. Unreviewed institute text can contain a personal name.
PUBLIC_UNITS = {
    'Abteilung Zellbiologie Biozentrum Universität Basel',
    'Anatomisches Institut Universität Zürich',
    'Bio Engineering Laboratory D-BSSE ETH Zurich',
    'Biomedical Optics Research Laboratory Klinik für Neonatologie UniversitätsSpital Zürich',
    'Brain and Sound Lab Departement Biomedizin Universität Basel',
    'Departement Biomedizin Universität Basel',
    'Department of Computational Biology (DBC) Faculté de Biologie et de Médecine Université de Lausanne',
    'Department of Epidemiology and Public Health Swiss Tropical and Public Health Institute',
    'Département de Pathologie et Immunologie Faculté de Médecine Université de Genève',
    'Département de physiologie cellulaire et métabolisme Université de Genève',
    'Département de radiologie médicale Centre Hospitalier Universitaire Vaudois University of Lausanne',
    'Dépt des Neurosciences Fondamentales Faculté de Médecine Université de Genève',
    'Epidemiology, Biostatistics and Prevention I Department of Epidemiology Universität Zürich',
    'Functional Brain Mapping Lab Université de Genève',
    'Institut für Biochemie und Molekulare Medizin Universität Bern',
    'Institut für Experimentelle Immunologie Universität Zürich',
    'Institut für Infektionskrankheiten Universität Bern',
    'Institut für Neurowissenschaften ETH Zürich',
    'Institut für Pharmakologie und Toxikologie Universität Zürich',
    'Institut für Physiologie Medizinische Fakultät Universität Bern',
    'Institute of Microbiology Department of Biology ETH Zürich',
    'Institute of Social and Preventive Medicine University of Bern',
    'Klinik für Med. Onkologie und Hämatologie Universitätsspital Zürich Labor für Molekulare Leukämiefoschung',
    'Lab. de Biologie Moléculaire et Cellulaire Institut de Biologie Université de Neuchâtel',
    'Lab. of Inorganic Chemistry Dept. of Chemistry and Applied Biosciences ETH Zürich',
    'Lab. of Translational Nutrition Biology D-HEST ETH-Zürich',
    'Labor für Experimentelle Immunologie Departement Biomedizin Universitätsspital Basel',
    'Labor für Herz- und Gefässchirurgie Departement für Herz- und Gefässchirurgie Inselspital, Universitätsspital Bern',
    'Labor für Humanernährung Institut für Lebensmittel, Ernährung und Gesundheit, ETH Zürich',
    'Labor für Zellbiologie der Netzhaut Augenklinik Universität Zürich',
    "Laboratoire d'Immunopathologie du Sida Service d'Immunologie et d'Allergie",
    "Laboratoire d'intégration et système physiologie EPFL",
    'Laboratoire de Génétique Comportementale Sciences de la Vie - Brain Mind Institute Ecole Polytechnique Fédérale de Lausanne',
    'Laboratoire de Génétique Sciences III Université de Genève',
    'Laboratoire de Microbiologie Institut de Biologie Université de Neuchâtel',
    'Laboratoire de Neurosciences Cognitives Brain Mind Institute Faculté des sciences de la vie',
    'Laboratoire de Recherche en Neuroimagerie Departement de Neuroscience Cliniques CHUV',
    'Laboratoire de biomatériaux pour Immunoengineering EPFL - STI - IBI-STI - LBI',
    'Laboratoire de mécanismes synaptiques EPFL - SV - BMI - LSYM',
    'Laboratoire de neurothérapies cellulaires et moléculaires CHUV',
    'Laboratoire de recherche en neuroimagerie CHUV',
    'Laboratoire de virologie et génétique FSV-GHI EPFL',
    'Laboratory of Cancer Immunology Department of Biomedicine University of Basel',
    'Laboratory of Cognitive Neuroscience EPFL – SV - CNP – LNCO',
    'Laboratory of Neural Circuit Dynamics Brain Research Institute Universität Zürich',
    'Neural Control of Movement Lab D-HEST ETH Zürich',
    'Neural Control of Movement lab Department of Health Sciences and Technology ETH Zürich',
    'Neurologische Klinik Universitätsspital Zürich',
    'Neurologische Klinik und Poliklinik Universitätsspital Basel',
    'Schlaflabor Neurologische Klinik Universitätsspital Zürich',
    'Society, Gender and Health Department of Epidemiology and Public Health Swiss Tropical and Public Health Institute',
    'Structural Plant Biology Laboratory Department of Botany and Plant Biology University of Geneva',
    'Transplantation Immunopathology Laboratory CHUV Transplantation Center University of Lausanne',
    'Universitätsklinik für Kinder- und Jugendpsychiatrie und Psychotherapie Universitäre Psychiatrische Dienste Bern',
    'Universitätsklinik für Neurologie Inselspital Universität Bern',
    'Zentrum für Paraplegie Universitätsklinik Balgrist',
}

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def clean(text):
    return ' '.join(text.split())

def read(folder, stem):
    with (folder/(stem+'.csv')).open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f,delimiter=';')

def receipt(folder, stem):
    url = BASE+'datasets/'+stem+'.csv'
    path = folder/(stem+'.csv')
    head = (folder/(stem+'.headers')).read_text()
    date = email.utils.parsedate_to_datetime(re.findall(r'(?im)^last-modified: (.+)$',head)[-1])
    lengths = re.findall(r'(?im)^content-length: (\d+)$',head)
    size = path.stat().st_size
    require(not lengths or size==int(lengths[-1]), 'Truncated SNSF file')
    with path.open('rb') as f:
        digest = hashlib.file_digest(f,'sha256').hexdigest()
    return dict(url=url,sha256=digest,size=size,date=date.date().isoformat(),
                utc=dt.datetime.fromtimestamp(path.stat().st_mtime,dt.timezone.utc).isoformat())

def download(folder, stem):
    subprocess.run(['curl','-q','--silent','--show-error','--fail','--proto','=https',
        '--max-filesize','450000000','--max-time','124','--retry','1','--retry-max-time','135',
        '-D',str(folder/(stem+'.headers')),'-o',str(folder/(stem+'.csv')),BASE+'datasets/'+stem+'.csv'], check=True)

def award(r, year):
    if (r['MainFieldOfResearch_LevelA'] not in ('Biomedical and Clinical Sciences','Health Sciences')
        or r['InstituteCountry']!='Switzerland'
        or r['FundingInstrumentLevel1'] not in ('Projects','Programmes','Careers')
        or not ('2018'<=r['CallDecisionYear']<=str(year))):
        return
    org=clean(r['ResearchInstitution'])
    if not org or org.endswith((' – FINST',' – NPO',' – IACH',' – NA')):
        return
    k=r['GrantNumber']
    require(re.fullmatch('[0-9]+',k), 'Unexpected grant identifier')
    a=Decimal(r['AmountGrantedAllSets'] or 0)
    if a<=0:
        return
    require(a.is_finite() and a*100==int(a*100), 'Unexpected CHF precision')
    def date(v):
        return dt.date.fromisoformat(v[:10]).isoformat() if v else ''
    return dict(id=k,title=r['TitleEnglish'] or r['Title'],org=org,orgId=org,
                country='Switzerland',unit=clean(r['Institute']),amount=format(a,'.2f'),
                currency='CHF',start=date(r['EffectiveGrantStartDate']),end=date(r['EffectiveGrantEndDate']),
                url=BASE+'grants/grant/'+k,subject=r['MainFieldOfResearch_LevelB'] or r['MainFieldOfResearch_LevelA'],
                people=[],papers=[],lead=clean(r['ResponsibleApplicantName']))

def article(r, year, start):
    def get(key):
        return clean(r['ScientificPublication_'+key])
    y=get('Year')
    if (get('Type') not in ('Original contribution to science journal','Review article')
        or get('State')!='Published' or get('PeerReviewStatus')!='peer-reviewed'
        or not re.fullmatch('[0-9]{4}',y) or not year-2<=int(y)<=year or y<start[:4]):
        return
    doi=re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',get('DOI').lower())
    if not re.fullmatch(r'10\.\d{4,9}/[^\s"<>]+',doi):
        return
    return dict(doi=doi,title=get('Title'),journal=get('PublicationTitle'),year=int(y),
                pmid='',url='https://doi.org/'+doi,grantTag=r['GrantNumber'])

def project(grants):
    role_ids={r:'SNSF-role-%04d'%i for i,r in enumerate(sorted({p['id'] for g in grants for p in g['people']}),1)}
    return [dict(g,title='SNSF · '+g['subject'],unit=g['unit'] if g['unit'] in PUBLIC_UNITS else '',
                 people=[dict(name='',id=role_ids[p['id']],role=p['role']) for p in g['people']],
                 papers=[dict(p,title='') for p in g['papers']]) for g in grants]

def collect(folder, public):
    receipts=[receipt(folder,k) for k in FILES]
    dates={t['date'] for t in receipts}
    require(len(dates)==1, 'Exports from inconsistent release days')
    date=dates.pop()
    year=int(date[:4])
    grants={}
    for r in read(folder,FILES[0]):
        g=award(r,year)
        if g:
            require(g['id'] not in grants,'Duplicate project')
            grants[g['id']]=g
    pairs={}
    for r in read(folder,FILES[2]):
        k=r['GrantNumber']
        if k not in grants:
            continue
        p=article(r,year,grants[k]['start'])
        if p:
            pairs.setdefault((k,p['doi']),p)
    for (k,d),p in sorted(pairs.items()):
        grants[k]['papers'].append(p)
    grants={k:g for k,g in grants.items() if g['papers']}
    for r in read(folder,FILES[1]):
        for field,role in [('ResponsibleApplicantGrantNumber','Responsible applicant'),
                           ('CoApplicantGrantNumber','Co-applicant')]:
            for k in sorted(set(r[field].split(';')) & grants.keys()):
                name=clean(r['FirstName']+' '+r['LastName'])
                if role=='Responsible applicant':
                    require(name==grants[k]['lead'],'Responsible applicant mismatch')
                require(r['PersonNumber'].isdigit(),'Unexpected person identifier')
                grants[k]['people'].append(dict(name=name,id=r['PersonNumber'],role=role,orcid=r['ORCID']))
    rows=sorted(grants.values(),key=lambda g:int(g['id']),reverse=True)[:1000]
    require(len(rows)>=100,'Unexpectedly few SNSF projects')
    for g in rows:
        del g['lead']
        require(sum(p['role']=='Responsible applicant' for p in g['people'])==1,'Lead count mismatch')
        g['people'].sort(key=lambda p:(p['role']!='Responsible applicant',p['id']))
    return dict(edition='public' if public else 'private',grants=project(rows) if public else rows,
                attribution=ATTR,license=LICENCE,source=BASE+'datasets',sourceDate=date,receipts=receipts,
                scope=f'Swiss-hosted SNSF health and biomedical awards decided since 2018 with peer-reviewed journal outputs in {year-2}–{year}. Approved CHF, up to 1,000 highest grant numbers.')

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--public',action='store_true')
    ap.add_argument('--replay',type=Path)
    ap.add_argument('--freeze',type=Path)
    args=ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        folder=args.replay or args.freeze or Path(tmp)
        if not args.replay:
            folder.mkdir(exist_ok=True,parents=True)
            with ThreadPoolExecutor(max_workers=3) as pool:
                list(pool.map(lambda stem:download(folder,stem),FILES))
        data=collect(folder,args.public)
        args.out.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
