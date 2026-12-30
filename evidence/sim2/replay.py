# SPDX-License-Identifier: 0BSD
"""Independent direct decoding of two losslessly compressed publisher PDF objects."""
from pathlib import Path
import hashlib, json, sys, zlib
from statistics import median

root=Path(__file__).resolve().parents[2]/'docs'/'sim2'
sha=lambda data: hashlib.sha256(data).hexdigest()
pdf_hash='af12bc0186d8adde71986e392064de76bf55193c56dc1cc09fa4bebb734c8fb3'
genes='MAN1A2 MAN1B1 ENGASE MAPK1 UBA7 ADAP1 BMP2K EHBP1L1 CX3CL1 GSK3A SCLY DCAF15 EPS8L1'.split()
centers=[(152,256),(499,601),(838,950),(1174,1289),(154,256),(499,601),(838,948),
         (1182,1291),(151,254),(493,599),(840,951),(1181,1292),(143,250)]
W,H=1378,950

def extract(pdf):
    if sha(pdf)!=pdf_hash:
        raise ValueError('Different PDF revision')
    for number,n,size in [(5,24,266667),(6,28,266081)]:
        marker=b'\r%d 0 obj<</Length %d/Filter/FlateDecode/Width 1378/Height 950/BitsPerComponent 8/ColorSpace/DeviceRGB/Type/XObject/Subtype/Image>>stream\r\n'%(n,size)
        assert pdf.count(marker)==1
        payload=pdf.split(marker)[1][:size]
        assert len(zlib.decompress(payload))==W*H*3
        (root/f'{number}.zlib').write_bytes(payload)

def heights(rgb,j,threshold):
    # Select the bottom two runs of dark horizontal lines spanning the center of each bar.
    result=[]
    for x in centers[j]:
        runs=[]
        for y in range(j//4*238+60,j//4*238+190):
            k=3*(W*y+x)
            if median(rgb[k-39:k+42:3])<threshold:
                if not runs or y>runs[-1][-1]+1:
                    runs.append([])
                runs[-1].append(y)
        assert len(runs)>=2
        top,base=runs[-2][0],runs[-1][0]
        result.append([top,base,base-top])
    return result

def audit():
    a,b=[zlib.decompress((root/f'{n}.zlib').read_bytes()) for n in (5,6)]
    assert len(a)==len(b)==W*H*3
    diffs=[abs(i-j) for i,j in zip(a,b)]
    rows=[]
    for j,name in enumerate(genes):
        x,y=347*(j%4)+80,238*(j//4)+60
        def interior(image):
            return b''.join(image[3*(u*W+x):3*(u*W+x+233)] for u in range(y,y+136))
        left,right=map(interior,(a,b))
        delta=[abs(i-k) for i,k in zip(left,right)]
        # Interior pixels only, without titles and most tick annotations.
        rows.append(dict(gene=name,x=x,y=y,centers=centers[j],fig5=heights(a,j,100),
                         fig6=heights(b,j,100),maxDelta=max(delta),changed=len(delta)-delta.count(0)))
    controls={}
    for threshold in (80,100,120):
        va,vb=[[heights(image,j,threshold) for j in range(13)] for image in (a,b)]
        controls[threshold]=dict(equalBars=sum(x==y for v,w in zip(va,vb) for x,y in zip(v,w)),
            otherPairsEqual=sum(x==y for i,x in enumerate(va) for j,y in enumerate(vb) if i!=j))
    return dict(pdfHash=pdf_hash,rawHashes=[sha(a),sha(b)],sampleCount=len(diffs),
                maxDelta=max(diffs),changed=len(diffs)-diffs.count(0),controls=controls,rows=rows)

if __name__=='__main__':
    if len(sys.argv)==2:
        extract(Path(sys.argv[1]).read_bytes())
    receipt=root/'measurement.json'
    result=json.dumps(audit(),indent=2)+'\n'
    if len(sys.argv)==2:
        receipt.write_text(result)
    elif receipt.read_text()!=result:
        raise SystemExit('Measurement changed')
    print(result[:600])
