"""Replay specific figure measurements from pinned, independently retrieved files."""
import json, pathlib, hashlib, statistics
import cv2 as cv
import numpy as np
out=pathlib.Path('out')
d=json.loads(pathlib.Path('docs/attachment-a.json').read_text())
for name,url,digest in d['assets']:
    assert hashlib.sha256((out/name).read_bytes()).hexdigest()==digest,name
def read(pmc,idx):
    name=sorted(a[0] for a in d['assets'] if '_PMC'+str(pmc)+'.' in a[0])[idx-1]
    return cv.imread(str(out/name),0)
def measure(label,im,x,y,u,v,w,h):
    a=im[y:y+h,x:x+w]
    b=im[v:v+h,u:u+w]
    assert a.shape==b.shape==(h,w)
    r=statistics.correlation(a.ravel().tolist(),b.ravel().tolist())
    print('CHECK',label,[x,y,u,v,w,h],round(r,5),round(np.mean(a==b),5))
    return r

measure('BCMA-grid',read(6728221,1),105,280,708,280,72,52)
measure('APRIL-axis',read(6367000,7),193,187,600,187,72,52)
measure('APRIL-cloud',read(6367000,7),231,374,432,374,50,20)
measure('APRIL-cloud2',read(6367000,7),231,374,641,374,50,20)
measure('BCMA-table',read(10940063,10),149,263,404,263,72,52)
for i in range(5):
 for j in range(i+1,5):
    for y in [799,965]:
        measure('OC'+str((i,j)),read(5034739,1),[136,258,381,505,633][i],y,[136,258,381,505,633][j],y,67,30)

# Additional search for fine-grained patterns without relying on SIFT.
cv.setNumThreads(1)
cv.setRNGSeed(82)
files=sorted(x[0] for x in d['assets'])
ims=[]; ds=[]; loc=[]
for i,f in enumerate(files):
    z=cv.imread(str(out/f),0).astype('f')
    hp=z-cv.GaussianBlur(z,(9,9),1.6)
    ims.append(hp)
    for y in range(6,z.shape[0]-31,10):
        for x in range(6,z.shape[1]-31,10):
            a=hp[y:y+24,x:x+24]
            if np.count_nonzero(abs(a)>9)<200:continue
            b=cv.resize(a,(8,8),interpolation=cv.INTER_AREA).ravel()
            ds.append(b/(np.linalg.norm(b)+.001))
            loc.append((i,x,y))
D=np.stack(ds)
res={}
for matches in cv.FlannBasedMatcher(dict(algorithm=1,trees=5),dict(checks=64)).knnMatch(D,D,k=6):
    i,x,y=loc[matches[0].queryIdx]
    a=ims[i][y:y+24,x:x+24]
    for m in matches[1:]:
        j,u,v=loc[m.trainIdx]
        if i==j and abs(u-x)<30 and abs(v-y)<30:continue
        _,r,_,(dx,dy)=cv.minMaxLoc(cv.matchTemplate(ims[j][v-5:v+29,u-5:u+29],a,cv.TM_CCOEFF_NORMED))
        if r<.60:continue
        U=u+dx-5; V=v+dy-5
        b=ims[j][V:V+24,U:U+24]
        def spread(a,b):
            A=a.reshape(3,8,3,8).transpose(0,2,1,3).reshape(9,64)
            B=b.reshape(3,8,3,8).transpose(0,2,1,3).reshape(9,64)
            return (A*B).sum(1)/np.sqrt((1+(A*A).sum(1))*(1+(B*B).sum(1)))
        s=float(np.mean(spread(a,b)))*r
        key=(i,j,U-x,V-y)
        res[key]=max(res.get(key,(-2,)),(s,i,x,y,j,U,V))
for i in range(len(files)):
    for s,i1,x,y,j,u,v in sorted([r for r in res.values() if r[1]==i],reverse=True)[:3]:
        print('DENSE',i,x,y,j,u,v,round(s,4))
        if s<.50:continue
        def roi(k,X,Y):
            return cv.copyMakeBorder(cv.imread(str(out/files[k]),0),36,36,36,36,cv.BORDER_CONSTANT,value=255)[Y:Y+96,X:X+96]
        import base64
        print('LOOK',str((i,x,y)).replace(' ',''),base64.b64encode(cv.imencode('.jpg',np.hstack([roi(i,x,y),roi(j,u,v)]),[cv.IMWRITE_JPEG_QUALITY,60])[1]).decode())
