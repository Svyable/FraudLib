"""Separate live reads. No bulk scanner or discovery artifact imported."""
import requests, math, re, hashlib

for n,pmid,outcome,expected in [
    ('NCT00931528','24691606','Percentage of Patients Maintaining Spontaneous',('5','1','9','0.49')),
    ('NCT00566852','23956241','Overall Survival',('1.06','0.86','1.31','0.025')),
    ('NCT00486525','24470004','Stimulated ln (IL-6)',('-0.079','-0.2','-0.042','0.2'))]:
    r=requests.get('https://clinicaltrials.gov/api/v2/studies/'+n,timeout=60)
    r.raise_for_status()
    data=r.json()
    assert pmid in [x.get('pmid') for x in data['protocolSection']['referencesModule']['references']]
    measures=data['resultsSection']['outcomeMeasuresModule']['outcomeMeasures']
    m,=[x for x in measures if x['title'].startswith(outcome) and any(y.get('pValue')==expected[-1] for y in x.get('analyses',[]))]
    x,=[y for y in m['analyses'] if y.get('pValue')==expected[-1]]
    assert tuple(x[k] for k in ('paramValue','ciLowerLimit','ciUpperLimit','pValue'))==expected
    assert x['ciPctValue']=='95'
    print('REPLAY',n,hashlib.sha256(r.content).hexdigest(),m.get('denoms'),str(m.get('classes'))[:450])
    if n=='NCT00566852':
        assert 'alpha of 0.025' in x['groupDescription']
        se=math.log(1.31/.86)/3.92
        print('WALD tail',math.erfc(math.log(1.06)/se/math.sqrt(2))/2)
    if n=='NCT00486525':
        assert x['dispersionValue']=='0.062'
        print('WALD bounds',[-.079+i*.062 for i in (-1.96,1.96)])
    if n=='NCT00931528':
        counts=m['denoms'][0]['counts']
        rates=m['classes'][0]['categories'][0]['measurements']
        assert [(v['groupId'],v['value']) for v in counts]==[('OG000','80'),('OG001','61')]
        assert [(v['groupId'],v['value']) for v in rates]==[('OG000','79'),('OG001','74')]
        def reconstruct(size,percent):
            k,=[i for i in range(size+1) if (2*percent-1)*size<=200*i<(2*percent+1)*size]
            return k
        a,b=reconstruct(80,79),reconstruct(61,74)
        u,v=a/80,b/61
        half=1.96*math.sqrt(u*(1-u)/80+v*(1-v)/61)
        pooled=(a+b)/141
        z=(u-v)/math.sqrt(pooled*(1-pooled)*(1/80+1/61))
        p=math.erfc(abs(z)/math.sqrt(2))
        assert (a,b)==(63,45) and round(p,2)==.49
        assert [round(100*(u-v+d)) for d in [-half,half]]==[-9,19]
        print('Independent reconstruction',a,b,u-v,half,p)
        url='https://www.ebi.ac.uk/europepmc/webservices/rest/PMC4669050/fullTextXML'
        import xml.etree.ElementTree as ET
        for src in ['https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id=24691606&retmode=xml','https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_xml/PMC4669050/unicode','https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:24691606%20AND%20SRC:MED&resultType=core&format=xml',url]:
            try:
                article=requests.get(src,timeout=25)
            except requests.RequestException:
                continue
            if article.ok and len(article.content)>1000:
                text=' '.join(ET.fromstring(article.content).itertext())
                if re.search(r'absolute difference of 5%\s*\(95% CI,\s*[−–-]9% to 19%\)',text):
                    print('Publication verified',src,hashlib.sha256(article.content).hexdigest())
                    break
        else:
            raise RuntimeError('Could not verify the published interval')
