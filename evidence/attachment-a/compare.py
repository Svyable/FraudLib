"""Exploratory screen. Repeated labels, controls and merged channels can yield matches."""
import cv2 as cv, numpy as np, json, pathlib, collections, base64
cv.setNumThreads(1)
out=pathlib.Path('out')
files=sorted(x[0] for x in json.loads((out/'assets.json').read_text()) if x)
results=[]
for paper in sorted(set(f.split('_')[1] for f in files)):
    names=[f for f in files if f.split('_')[1]==paper]
    images=[cv.imread(str(out/f),0) for f in names]
    print('ORDER',paper,json.dumps(names))
    for op in ['same','flip','vertical','rotate']:
        features=[]; positions=[]
        for i,im in enumerate(images):
            if im is None or im.size>6000000: continue
            for side in range(1 if op=='same' else 2):
                a=im if not side else cv.flip(im,dict(flip=1,vertical=0,rotate=-1)[op])
                key,d=cv.SIFT_create(nfeatures=1700,contrastThreshold=.02).detectAndCompute(a,None)
                if d is None: continue
                features.append(d)
                positions.extend((i,side,*p.pt) for p in key)
        if len(positions)<6: continue
        d=np.concatenate(features)
        cv.setRNGSeed(82)
        votes=collections.defaultdict(list)
        for ms in cv.FlannBasedMatcher(dict(algorithm=1,trees=4),dict(checks=64)).knnMatch(d,d,k=5):
            i,s,x,y=positions[ms[0].queryIdx]
            if s: continue
            for m in ms[1:]:
                j,t,u,v=positions[m.trainIdx]
                if m.distance>240 or i>j or (op!='same' and not t):continue
                if i==j:
                    xx=images[j].shape[1]-u if op in ('flip','rotate') else u
                    yy=images[j].shape[0]-v if op in ('vertical','rotate') else v
                    if (x-xx)**2+(y-yy)**2<900 or (x,y)>(xx,yy):continue
                votes[i,j,round((u-x)/4),round((v-y)/4)].append((x,y,u,v))
        pairs=[]
        for (i,j,_,_),pts in votes.items():
            if len(pts)<4:continue
            x,y,u,v=np.median(pts,0).round().astype(int)
            A=images[i]; B=images[j] if op=='same' else cv.flip(images[j],dict(flip=1,vertical=0,rotate=-1)[op])
            w=min(36,x,A.shape[1]-x,u-4,B.shape[1]-u-4)
            h=min(26,y,A.shape[0]-y,v-4,B.shape[0]-v-4)
            if min(w,h)<9:continue
            a=A[y-h:y+h,x-w:x+w]; b=B[v-h-4:v+h+4,u-w-4:u+w+4]
            _,r,_,(dx,dy)=cv.minMaxLoc(cv.matchTemplate(b,a,cv.TM_CCOEFF_NORMED))
            b=b[dy:dy+2*h,dx:dx+2*w]
            def hp(z):
                z=z.astype('f')
                z-=cv.GaussianBlur(z,(7,7),1.4)
                return z-z.mean(0)-z.mean(1)[:,None]+z.mean()
            q=np.corrcoef(hp(a).ravel(),hp(b).ravel())[0,1]
            if not np.isfinite(q):continue
            score=len(pts)**.5*(.2+max(q,0))*(.2+max(r,0))*(.2+np.mean((a>6)&(a<248)))
            pairs.append([round(float(score),3),len(pts),round(r,5),round(float(q),5),i,j,*map(int,[x,y,u+dx-4,v+dy-4,w,h])])
        for row in sorted(pairs,reverse=True)[:12]:
            print('PAIR',paper,op,json.dumps(row))
            results.append([paper,op,row])
(out/'scores.json').write_text(json.dumps(results))
