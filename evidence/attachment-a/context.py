"""Optional small context previews for checking if scores reflect text, controls or data."""
import cv2 as cv, numpy as np, json, pathlib,base64
out=pathlib.Path("out")
files=sorted(x[0] for x in json.loads((out/'assets.json').read_text()) if x)

def show(name,a,quality=60):
    print('LOOK',name,base64.b64encode(cv.imencode('.jpg',a,[cv.IMWRITE_JPEG_QUALITY,quality])[1]).decode())
for paper in sorted(set(f.split('_')[1] for f in files)):
    names=[f for f in files if f.split('_')[1]==paper]
    for i,f in enumerate(names):
        im=cv.imread(str(out/f),0)
        h,w=im.shape
        print("SIZE",f,w,h)
        if paper.startswith('PMC6367000') and i==6:
            show('APRIL',im[:450],85)
        if paper.startswith('PMC6728221') and i==0:
            show('BCMA',im,80)
        if paper.startswith('PMC5034739') and i==0:
            show('osteo',im[715:1030],85)
        show(paper[3:10]+'-'+str(i+1),cv.resize(im,(160,round(160*h/w)),interpolation=cv.INTER_AREA),45)
