"""A negative control. Equal weights fail but a common positive weighting works.
No inference about the weighting used by the paper. Optional --fetch requires pdftotext.
"""
from fractions import Fraction as F
from urllib.request import urlopen
from hashlib import sha256
from subprocess import check_output
import sys, re
# Touvron et al., Llama 2, arXiv 2307.09288v2 Table 7 page 12.
# Complete rows only. Meta Helpfulness, Meta Safety, Anthropic Helpful,
# Anthropic Harmless, OpenAI Summarize, Stanford SHP, Avg. Tenths of a percent.
rows = {
    'SteamSHP-XL': [528,438,668,342,547,757,553],
    'Open Assistant': [538,534,677,684,717,550,630],
    'Safety RM': [562,645,554,747,717,652,643],
    'Helpfulness RM': [632,628,720,710,755,800,706]
}
if '--fetch' in sys.argv:
    pdf=urlopen('https://arxiv.org/pdf/2307.09288',timeout=60).read()
    assert sha256(pdf).hexdigest()=='1df284ce95f783002074bfe8f21d47c646b396ceb1736ea3ec0ea212fc070d91'
    page=check_output(['pdftotext','-layout','-','-'],input=pdf).decode().split('\f')[11]
    table=page.split('Table 7:')[0]
    assert 'SteamSHP-XL' in table and 'Avg' in table
    for name,r in rows.items():
        line,=[x for x in table.splitlines() if x.strip().startswith(name)]
        assert [int(t.replace('.','')) for t in re.findall(r'\d+\.\d',line)]==r
# Constructed weights, not reported sample sizes or estimates.
w=[13,12,13,4,23,6]
for name,r in rows.items():
    assert abs(sum(r[:-1])-6*r[-1])>6
    dot=sum(a*b for a,b in zip(r[:-1],w,strict=True))
    assert 2*abs(dot-sum(w)*r[-1]) < sum(w)
    print(name,'reported',r[-1]/10,'equal',F(sum(r[:-1]),60),'alternative',F(dot,10*sum(w)))
