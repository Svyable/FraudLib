"""Look for multi-feature affine agreement within figures nominated by the strip search."""
from screen import *
def search(keys):
    features=[]
    for k in keys:
        kp,d=cv.SIFT_create(nfeatures=3200,contrastThreshold=.025).detectAndCompute(read(k),None)
        if d is None or len(d)<8:continue
        features.append((k,np.float32([p.pt for p in kp]),d))
    hits=[]
    for j,(b,q,f) in enumerate(features):
        match=cv.FlannBasedMatcher(dict(algorithm=1,trees=4),dict(checks=48))
        match.add([f]);match.train()
        for a,p,d in features[:j]:
            if a.split('/')[0]==b.split('/')[0]:continue
            m=[u for u,v in match.knnMatch(d,k=2) if u.distance<.72*v.distance]
            if len(m)<5:continue
            x=np.float32([p[u.queryIdx] for u in m]);y=np.float32([q[u.trainIdx] for u in m])
            M,mask=cv.estimateAffinePartial2D(x,y,ransacReprojThreshold=2)
            if M is None or mask.sum()<5:continue
            sel=mask.ravel()>0
            if not .35<np.linalg.norm(M[0,:2])<3:continue
            if min(len(set(map(tuple,np.round(z[sel]/7)))) for z in (x,y))<5:continue
            A=read(a);B=read(b)
            C=cv.warpAffine(B,M,(A.shape[1],A.shape[0]),flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP,borderValue=255)
            u,v,w,h=cv.boundingRect(x[sel])
            u=max(0,u-12);v=max(0,v-12)
            s=A[v:v+h+24,u:u+w+24];t=C[v:v+h+24,u:u+w+24]
            r=np.corrcoef(s.ravel(),t.ravel())[0,1]
            if not np.isfinite(r):continue
            hits.append([int(mask.sum()),a,b,M.tolist(),[u,v,s.shape[1],s.shape[0]],round(float(r),4)])
    return hits
if __name__=='__main__':
    groups=json.load(open('evidence/cross-strips/subset.json'))
    records=[];hits=[]
    with ThreadPoolExecutor(8) as pool:
        tasks=[(k,'') for g in groups for k in g]
        records=[r for r in pool.map(fetch,tasks) if r]
    for g in groups:
        hits+=search([k for k in g if k in {r[0] for r in records}])
    print('SIFT',len(records),len(hits))
    (root/'scale.json').write_text(json.dumps([records,hits]))
    for i,row in enumerate(sorted(hits,key=lambda r:r[0]*max(0,r[-1]),reverse=True)[:48]):
        n,a,b,M,(x,y,w,h),r=row
        print('AFFINE',i,json.dumps(row))
        A=read(a);B=read(b)
        C=cv.warpAffine(B,np.array(M),(A.shape[1],A.shape[0]),flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP,borderValue=255)
        z=np.vstack([im[y:y+h,x:x+w] for im in [A,C]])
        preview('sift'+str(i),cv.resize(z,None,fx=min(1,260/max(w,h)),fy=min(1,260/max(w,h))))
