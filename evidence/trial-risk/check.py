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
    pmc={'23956241':'PMC3779047','24691606':'PMC4669050','24470004':'PMC3965259'}[pmid]
    for url in [f'https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc}/fullTextXML',f'https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_xml/{pmc}/unicode']:
        r=requests.get(url,timeout=50)
        if r.ok and len(r.content)>8000:
            import xml.etree.ElementTree as ET
            text=' '.join(ET.fromstring(r.content).itertext())
            print('PAPER',pmc,hashlib.sha256(r.content).hexdigest(),re.findall(r'.{0,60}(?:1\.06|absolute difference of 5|IL-6 levels|CA21661).{0,105}',text)[:5])
            break
