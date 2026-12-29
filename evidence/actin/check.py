"""Run in an empty scratch directory with Python 3, NumPy, Pillow, curl and Poppler."""
from pathlib import Path
from itertools import combinations
import hashlib
import json
import subprocess
import numpy as np
from PIL import Image

root = 'https://journals.plos.org/plosone/article/'
doi = '10.1371/journal.pone.0026615'
def source(file, url, digest):
    p = Path(file)
    if not p.exists():
        subprocess.run(['curl', '-fsSL', url, '-o', file], check=True)
    if hashlib.sha256(p.read_bytes()).hexdigest() != digest:
        raise ValueError('Source changed, review separately: '+file)

source('notchigu',root+'figure/image?size=original&id='+doi+'.g001',
       'aff913c5b99311391a451c679d25b94da42c3db9665fc79a423b6aac4c077649')
source('notchile',root+'file?id='+doi+'&type=printable',
       '436ef7f4daf4bb75bd8d97e12fa55275b6e8cda575695d0db23f03b063f36918')
subprocess.run(['pdfimages','-f','3','-l','3','-j','notchile','n'],check=True)
# Fixed horizontal extent. Allow a single vertical pixel either way in the PDF.
def measure(path, shifts):
    x = np.asarray(Image.open(path).convert('L'))
    scale = x.shape[1]/3884
    h = round(62*scale)
    result = {}
    for panel,left in [('A',700),('B',2500)]:
        l,r = round(left*scale),round((left+1120)*scale)
        def strip(y,dy):
            c = round(y*scale)+dy
            z = x[c-h:c+h,l:r].astype(float)
            z -= z.mean()
            return z/np.sqrt((z*z).sum())
        for name, centers in [('actin',[655,1196,1729,2251,2773,3287]),
                              ('target',[471,1009,1543,2071,2592,3104])]:
            for i,j in combinations(range(6),2):
                a = strip(centers[i],0)
                result[panel,name,i+1,j+1] = max(float((a*strip(centers[j],d)).sum()) for d in shifts)
    return result

a = measure('notchigu',[0])
b = measure('n-000.jpg',[-1,0,1])
pairs = []
for k in a:
    if min(a[k],b[k]) >= .99:
        pairs.append(k)
    print(*k,round(a[k],6),round(b[k],6))
if pairs != [('A','actin',i,j) for i,j in [(1,3),(2,4),(2,5),(4,5)]] + [
        ('B','actin',i,j) for i,j in [(1,4),(1,5),(2,3),(2,6),(3,6),(4,5)]]:
    raise ValueError('Unexpected match set')
source('award','https://api.usaspending.gov/api/v2/awards/ASST_NON_R01CA101753_075/',
       '40e1d1caf5e9ab8e156a6d9a9d98985eebeec2b5f5f1a176b6684c1a78b3370c')
r = json.loads(Path('award').read_bytes())
print(r['fain'],r['recipient']['recipient_name'],r['total_obligation'],r['period_of_performance'])
