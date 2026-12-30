"""Python 3, Pillow, Poppler pdfimages. Run in an empty scratch directory."""
import hashlib
import json
import subprocess
from pathlib import Path
from PIL import Image, ImageChops

base = 'https://journals.plos.org/plosone/article/'
doi = '10.1371/journal.pone.0028837'
def fetch(name, url, digest):
    path = Path(name)
    if not path.exists():
        subprocess.run(['curl','-fsSL',url,'-o',name],check=True)
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f'{name} changed. Review the new source separately.')

for i, sha in enumerate(['9a86d91c5a0743da5c497dadd5dd0cf09567ebc330e80f4676971a04738bfe94',
                         'af571c40d70b44b17a43f642feb32283d929bffa69619986e651e4b125b9debb'],5):
    fetch(f'{i}.tif',base+f'figure/image?size=original&id={doi}.g00{i}',sha)
fetch('fresh.pdf',base+f'file?id={doi}&type=printable',
      'af12bc0186d8adde71986e392064de76bf55193c56dc1cc09fa4bebb734c8fb3')
subprocess.run(['pdfimages','-f','6','-l','7','-png','fresh.pdf','chart'],check=True)

def check(files, expected):
    a,b = [Image.open(f).convert('RGB') for f in files]
    if a.size != b.size:
        raise ValueError('Image size changed')
    h = ImageChops.difference(a,b).histogram()
    observed = (a.size, sum(h[::256]), max(i%256 for i,n in enumerate(h) if n),
                sum(i%256*n for i,n in enumerate(h)))
    print(files,observed)
    if observed != expected:
        raise ValueError('Pixel comparison changed')
    return a,b

check(['chart-000.png','chart-002.png'],((1378,950),3763773,4,173717))
a,b = check(['5.tif','6.tif'],((2067,1425),8481814,4,370693))
# Fixed interiors of the plots, away from headings and outside frames.
# Compare dark and midtone masks at several thresholds. A shifted image
# is a sensitivity control, not a model for random independent experiments.
for t in (100,160,220):
    counts = [0,0]
    for i in range(13):
        x = [10,534,1060,1572][i%4]+145
        y = [16,374,738,1080][i//4]+80
        def mask(im,dx):
            return im.crop((x+dx,y,x+dx+300,y+185)).convert('L').point(
                lambda p: 255 if p<t else 0)
        for dx in (0,1):
            counts[dx] += ImageChops.difference(mask(a,0),mask(b,dx)).histogram()[255]
    print('threshold, disagreements at zero and one pixel', t, counts)

fetch('dod2','https://api.usaspending.gov/api/v2/awards/ASST_NON_W81XWH0910626_097/',
      'f9ec20325ac0ae7ad50defc019270d19c40abde2ae56c07170837c340c9760ad')
r=json.loads(Path('dod2').read_bytes())
for k in ['fain','description','total_obligation','total_outlay','period_of_performance']:
    print(k,r[k])
print(r['recipient']['recipient_name'])
