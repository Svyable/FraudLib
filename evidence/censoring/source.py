"""Recheck independently chosen low thresholds on trial Figure 1A and 1C."""
import hashlib
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image
import requests

url = ('https://cinj.org/sites/cinj/files/documents/Combined%20Nivolumab%20and%20'
       'Ipilimumab%20or%20Monotherapy%20in%20Untreated%20Melanoma.pdf')
r = requests.get(url,timeout=60)
r.raise_for_status()
digest = hashlib.sha256(r.content).hexdigest()
print('Primary PDF',digest)
assert digest=='23892fc13522a3d900badd0c60b9a55299ad1385be051a91ec506a825383ca28'
with tempfile.TemporaryDirectory() as tmp:
    pdf = Path(tmp)/'source.pdf'
    pdf.write_bytes(r.content)
    for scale in [2,3]:
        out = Path(tmp)/'page'
        subprocess.run(['pdftoppm','-f','6','-l','6','-singlefile','-png',
                        '-scale-to-x',str(1134*scale),'-scale-to-y',str(1512*scale),
                        str(pdf),str(out)],check=True)
        pixels = np.asarray(Image.open(out.with_suffix('.png')).convert('RGB')).astype(np.int16)
        for panel,top,bottom,floors in [('A',150.5,383,[40,15,45]),('C',973,1205.5,[30,10,40])]:
            # x coordinates 704..722 lie between months 12 and 13.
            red,green,blue = pixels[round(top*scale):round(bottom*scale),704*scale:722*scale].transpose(2,0,1)
            for label,mask,floor in zip(['N','I','NI'],[blue-np.maximum(red,green)>25,
                    green-np.maximum(red,blue)>25,red-np.maximum(green,blue)>35],floors):
                y,x = np.nonzero(mask)
                assert len(set(x))>=3*scale,(panel,label,len(x))
                rates=100*(bottom-(y+round(top*scale)+.5)/scale)/(bottom-top)
                print('TRIAL',scale,panel,label,len(set(x)),np.percentile(rates,[0,50,100]))
                assert rates.min()>floor
