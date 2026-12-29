"""Build a public projection from the four review summaries and the screen."""
import hashlib
import json
import re
import sys
from pathlib import Path
import screen

base=Path(__file__).resolve().parent
docs=base.parents[1]/'docs'
load=lambda name:json.loads((base/name).read_text())
data={k:load(k+'/summary.json')for k in ['papers','history','nih','cms']}
s=load('screen.json')
screen.verify(s)
s.pop('freshRatios')
data['screen']=s
assert data['history']['studies']==data['papers']['studies']==89
assert data['nih']['cohort']==data['cms']['trials']==511
assert data['nih']['cms']==data['cms']['matched']==9
assert data['nih']['reviewedTables']==data['papers']['review_categories']['reported_arm_means']
assert [s['total']['flags'],s['fresh']['flags'],s['fresh']['stress']]==[337,88,28]
assert data['nih']['usd']==2458547128 and data['cms']['cents']==846764453
assert [data['nih'][k]for k in ('nih','both','either')]==[225,1,233]
bundle=docs/'followup-data.js'
payload='window.reviewRelease='+json.dumps(data,sort_keys=True,separators=(',',':'))+';\n'
assert not re.search(r'NCT[0-9]{8}|<|https?://',payload)
if '--write' in sys.argv:
    bundle.write_text(payload)
assert bundle.read_text()==payload
page=docs/'observatory.html'
text=page.read_text()
for filename in ['followup-data.js','followup.js']:
    url=filename+'?v='+hashlib.sha256((docs/filename).read_bytes()).hexdigest()[:12]
    if '--write' in sys.argv:
        text=re.sub(re.escape(filename)+r'\?v=[0-9a-f]{12}',url,text)
    assert text.count(url)==1
if '--write' in sys.argv:
    page.write_text(text)
print('Review projection and script versions agree')
