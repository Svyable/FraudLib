# SPDX-License-Identifier: 0BSD
"""Check the fitted locations by shrinking the target with a different decoder."""
from pathlib import Path
from statistics import correlation
from PIL import Image

folder=Path(__file__).resolve().parents[2]/'docs/colonies'
source,target=[Image.open(folder/f'pone.0041171.g00{i}.jpg').convert('L') for i in (1,7)]
for left,y,w,expected in [(240,122,68,.954),(328,244,71,.977)]:
    a=source.crop((left,344,left+50,394))
    b=target.crop((158,y,158+w,y+w)).resize((50,50),Image.Resampling.LANCZOS)
    r=correlation(list(a.tobytes()),list(b.tobytes()))
    assert abs(r-expected)<.002
    print('Reverse resampling',left,r)

# Single interior columns, counting dark pixels instead of detecting edges.
for im,base,depth,columns,expected in [
    (source,610,150,[288,338],[105,30]),
    (target,340,218,[527,671],[215,81])
]:
    for cutoff in [80,120,150]:
        h=[sum(im.getpixel((x,y))<cutoff for y in range(base-depth,base)) for x in columns]
        print('Dark pixels',cutoff,h)
        assert all(abs(a-b)<=1 for a,b in zip(h,expected))
