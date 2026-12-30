"""Independent calibration on a schematic. No biological data in this comparison."""
from screen import get,bucket,digest,root,json,ET
from PIL import Image
from statistics import correlation
from io import BytesIO
import requests
keys=["PMC8024269.1/41598_2021_87283_Fig5_HTML.jpg","PMC5820273.1/41598_2018_21478_Fig2_HTML.jpg"]
expected=json.load(open('docs/cross-strips.json'))['calibration']
images=[]
for key,pmid in zip(keys,['33824419','29463813']):
    folder=key.split('/')[0]
    xml=ET.fromstring(get(bucket+folder+'/'+folder+'.xml'))
    assert xml.find(".//article-id[@pub-id-type='pmid']").text==pmid
    raw=get(bucket+key)
    assert digest(raw)==expected['figures'][len(images)]['sha256']
    print('SCHEMATIC',pmid,key,digest(raw))
    (root/(pmid+'.jpg')).write_bytes(raw)
    images.append(Image.open(BytesIO(raw)).convert('L'))
a=images[0].crop((279,115,369,208))
b=images[1].crop((323,974,383,1036))
def score(im):return correlation(list(a.getdata()),list(im.getdata()))
r=score(b.resize(a.size,Image.Resampling.BILINEAR))
print('PILLOW schematic at fixed 2:3 scale',r)
assert abs(r-expected['raw'])<.00005
for pmid in ['33824419','29463813']:
    z=json.loads(get('https://www.ebi.ac.uk/europepmc/webservices/rest/search',params={'query':'SRC:MED AND EXT_ID:'+pmid,'format':'json','resultType':'core'}))['resultList']['result'][0]
    print('SCHEMATIC META',pmid,z.get('pubTypeList'),z.get('commentCorrectionList'),z.get('grantsList'))
    assert 'Retracted Publication' not in z['pubTypeList']['pubType']
try:
    links=requests.post('https://api.reporter.nih.gov/v2/publications/search',json={'criteria':{'pmids':[33824419,29463813]},'limit':500},timeout=30).json()
    for g in links['results']:print('SCHEMATIC LINK',g['pmid'],g['coreproject'],g['applid'])
except Exception as e:print('Grant lookup unavailable',str(e)[:120])
