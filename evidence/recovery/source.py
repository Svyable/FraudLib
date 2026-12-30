"""Read public aggregate statements and check PubMed links to updates."""
import hashlib, re, requests
import xml.etree.ElementTree as ET

def fetch(url, **params):
    r=requests.get(url,params=params,timeout=60)
    r.raise_for_status()
    print('SHA',url.split('/')[-1],hashlib.sha256(r.content).hexdigest())
    return ET.fromstring(r.content)

def clean(node):
    return ' '.join(''.join(node.itertext()).split()).translate(str.maketrans('–−','--'))

if __name__=='__main__':
    doc=fetch('https://pmc-oa-opendata.s3.amazonaws.com/PMC12947078.1/PMC12947078.1.xml')
    print('PAPER',doc.findtext('.//article-id[@pub-id-type="pmid"]'))
    for p in doc.findall('.//body//p'):
        t=clean(p)
        for key in ['322','262','171 deaths','high FLIPI','normal range','0 to 1 (52','last contact']:
            if key in t:
                j=t.index(key)
                print('NUM',t[max(j-12,0):j+125])
    for table in doc.iter('table-wrap'):
        print('TABLE',clean(table)[:250])
    pub=fetch('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi',
            db='pubmed',retmode='xml',id='23233710,29356608,41746629,38471061,24691606,18003960,18946061')
    for art in pub.findall('PubmedArticle'):
        pid=art.findtext('MedlineCitation/PMID')
        abstract=clean(art.find('.//Abstract'))
        print('PUB',pid,art.findtext('.//ArticleTitle')[:38],re.findall(r'NCT\d{8}',clean(art.find('.//Article'))),[x.get('RefType') for x in art.iter('CommentsCorrections')])
        print('TOKENS',pid,re.findall(r'\d+(?:\.\d+)?%|\b0?\.\d+\b',abstract)[:33])
