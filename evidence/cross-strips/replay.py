"""Fixed-coordinate test. Run from repo root with screen.py dependencies plus Pillow."""
from screen import get,digest,root,cv,np,json,Path
from PIL import Image
import io,statistics
def corr(x,y):
    return float(np.corrcoef(x.ravel(),y.ravel())[0,1])
def detail(a):
    z=a.astype('f')
    z-=cv.GaussianBlur(z,(9,9),1.6)
    return z-z.mean(0)-z.mean(1)[:,None]+z.mean()
def replay(d):
    images={}
    for k,s in d['sources'].items():
        assert s['url'].startswith('https://pmc-oa-opendata.s3.amazonaws.com/')
        b=get(s['url'])
        assert digest(b)==s['sha256']
        im=cv.imdecode(np.frombuffer(b,np.uint8),0)
        assert im.shape==(s['height'],s['width'])
        images[k]=(im,Image.open(io.BytesIO(b)).convert('L'))
        (root/(k+'.jpg')).write_bytes(b)
    for p in d['pairs']:
        w,h=p['w'],p['h']
        def crop(id):
            x,y=p[id]
            im,other=images[p[id+'Fig']]
            a=im[y:y+h,x:x+w]
            assert a.shape==(h,w) and min(x,y)>=0
            return a,list(other.crop((x,y,x+w,y+h)).getdata())
        a,A=crop('a');b,B=crop('b')
        assert d['sources'][p['aFig']]['doi']!=d['sources'][p['bFig']]['doi']
        raw=corr(a,b)
        q=corr(detail(a),detail(b))
        independent=statistics.correlation(A,B)
        halves=[corr(a[:,i:i+w//2],b[:,i:i+w//2]) for i in [0,w//2]]
        x,y=p['b']
        im=images[p['bFig']][0]
        ctl=[]
        for dy in range(-4*h,4*h+1,max(1,h//2)):
            for dx in range(-2*w,2*w+1,max(1,w//4)):
                if abs(dx)<w and abs(dy)<h:continue
                if min(x+dx,y+dy)<0:continue
                z=im[y+dy:y+dy+h,x+dx:x+dx+w]
                if z.shape==a.shape and z.std()>5:ctl.append(corr(a,z))
        stats=[round(v,5) for v in [raw,q,independent,*halves,max(ctl,default=-1),len(ctl),float((a==b).mean())]]
        print('FIXED',p['id'],json.dumps(stats))
        assert abs(raw-independent)<.025
        if 'stats' in p:assert np.allclose(p['stats'],stats,rtol=0,atol=.00005)
if __name__=='__main__':
    d=json.load(open('docs/cross-strips.json'))
    awards={r[0]:r for r in d['awards']}
    assert len(awards)==len(d['awards'])==25
    assert len(set(map(tuple,d['grants'])))==len(d['grants'])==36
    assert {s['pmid'] for s in d['sources'].values()}=={str(p) for p,c,a in d['grants']}
    assert all(awards[a][2]==c for p,c,a in d['grants'])
    assert all(not row['openalexRetracted'] and 'Retracted Publication' not in row['types'] for row in d['status'])
    assert all(p['stats'][:2]==[p['r'],p['hp']] for p in d['pairs'])
    replay(d)
