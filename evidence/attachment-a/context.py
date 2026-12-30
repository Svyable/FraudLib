"""Optional small context previews for checking if scores reflect text, controls or data."""
import cv2 as cv, numpy as np, json, pathlib,base64
out=pathlib.Path("out")
files=sorted(x[0] for x in json.loads((out/'assets.json').read_text()) if x)
scores=json.loads((out/'scores.json').read_text())
for paper in sorted(set(f.split('_')[1] for f in files)):
    names=[f for f in files if f.split('_')[1]==paper]
    pairs=sorted([r for p,op,r in scores if p==paper and op=='same'],reverse=True)
    for i in sorted(set([r[4] for r in pairs[:4]])):
        im=cv.imread(str(out/names[i]),0)
        h,w=im.shape
        a=cv.resize(im,(280,round(280*h/w)),interpolation=cv.INTER_AREA)
        print("CONTEXT",paper,i,w,h,base64.b64encode(cv.imencode('.jpg',a,[cv.IMWRITE_JPEG_QUALITY,48])[1]).decode())
