"""Render the two reviewed measurement comparisons from the checked receipts."""
from html import escape
import json
from pathlib import Path
from rates import rate_checks
from replay_model_size import summarize, D

docs=Path('../../../docs')
base='https://github.com/Svyable/FraudLib/blob/main/observatory/followup/counts/'
def page(name,title,lead,body):
    html=f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title} · FraudLib</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
*{{box-sizing:border-box}}body{{margin:0 auto;padding:4vw;max-width:960px;background:#f7f7f1;color:#143e37;font:17px/1.54 system-ui}}
h1,h2{{font-family:Georgia,serif;font-weight:normal;line-height:1.1}}h1{{font-size:clamp(34px,6vw,60px);max-width:21ch;margin:.6em 0}}h2{{font-size:31px;margin-top:1.45em}}
p{{max-width:78ch}}.intro{{font-size:20px}}a{{color:#056358;text-underline-offset:3px}}nav{{display:flex;flex-wrap:wrap;gap:14px;font-size:15px}}
table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}}td,th{{border-bottom:1px solid #c6d2c9;text-align:left;font-size:15px;padding:.75em .4em}}th{{color:#365348}}
b{{color:#93411c}}summary{{cursor:pointer}}details{{padding:12px 0;border-bottom:1px solid #c6d2c9}}
@media(max-width:680px){{table,tbody,tr,td{{display:block}}thead{{display:none}}td{{display:flex;justify-content:space-between;gap:12px;text-align:right;border:0;padding:4px 0}}td:before{{content:attr(data-header);color:#41635c;text-align:left}}tr{{padding:12px 0;border-bottom:1px solid #b8cfc6}}}}
</style></head><body><nav><a href="./">FraudLib</a><a href="semantics.html">Measurement review</a><a href="modelsize.html">Model size</a><a href="ratio.html">Rate audit</a></nav>
<main><h1>{title}</h1><p class="intro">{lead}</p>{body}</main></body></html>"""
    (docs/(name+'.html')).write_text(html)

def table(labels,rows):
    out='<table><thead><tr>'+''.join('<th>'+x+'</th>' for x in labels)+'</tr></thead><tbody>'
    for values in rows:
        out+='<tr>'+''.join(f'<td data-header="{label}">{value}</td>' for label,value in zip(labels,values,strict=True))+'</tr>'
    return out+'</tbody></table>'

def models():
    manifest=json.loads(Path('model_size_manifest.json').read_text())
    moments=json.loads(Path('model_size_moments.json').read_text())
    full={k:summarize(v) for k,v in moments['all'].items()}
    alternatives=dict(full)
    alternatives['PIMP complete rows']=summarize(moments['pimp_complete'])
    rows=[]
    for method,reported in manifest['tables']['3A'].items():
        m,s=reported[3]
        (other,)= [k for k,v in alternatives.items() if [v[3][0],v[2][1]]==[D(m),D(s)]]
        a,b=full[method][3]
        rows.append([method,f'{m} ({s})',f'<b>{a} ({b})</b>',other])
    grid=table(['Method','Printed mean (SD)','Recomputed mean (SD)','Matching pair source'],rows)
    page('modelsize','Which column supplied the spread?',
    'Pooling the public simulation exports reproduces all 30 precision, recall and test-error summaries in Table 3A. None of its ten printed model-size pairs match the corresponding pooled counts.',
    f"""<p><a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC7456085/#Tab3">binomialRF · Table 3</a> · <a href="{base}MODEL_SIZE.md">Audit notes</a> · <a href="{base}replay_model_size.py">Replay</a></p>
<h2>Follow the 81.72</h2>
<p>The binomialRF row reports a mean model size of 81.72 and SD of 0.08. The public binomialRF records give <b>8.66 and 3.90</b>. The RFE records yield a mean model size of 81.72 and a <em>test-error</em> SD of 0.08. Their actual model-size SD is 58.39.</p>
<p>Across nine rows, a different method supplies both matching values when its size mean and test-error SD are paired. The last column below identifies that numerical match. It does not establish how the table was prepared.</p>{grid}
<details><summary>Why PIMP needs a separate check</summary><p>Of 12,804 PIMP records, 10,179 have undefined or missing precision and zero selected features. Restricting the analysis to the remaining 2,625 rows reproduces 1.47 for mean size and 0.11 for test-error SD. This restriction was tried after examining the data.</p></details>
<h2>What is established</h2><p>We pooled 128,040 usable method records from 26 exports and excluded 3,196 error records across all 32 files. Each method contributes 12,804 integer model sizes. We used per-column nonmissing values and sample SD. The results are descriptive and do not require independent rows.</p>
<p>The <a href="https://github.com/SamirRachidZaim/binomialRF_simulationStudy/blob/{manifest['commit']}/code/visualizeResults/visualize_results.R#L176-L198">public summary function</a> omits the size column. We cannot identify the final assembly step. A different analysis unit, such as scenario averages, would need separate evaluation. The <a href="https://doi.org/10.1186/s12859-020-03822-w">2020 correction</a> addresses references in the Discussion.</p>
<p>The six Table 3B pairs also fail the conditional integer bound. No matching 10,000-feature exports were verified, so those rows remain outside this reconstruction. The decisive materials would be the final table script, row keys, aggregation unit and missing-data policy. No inference about intent follows.</p>""")

def rates():
    rows=rate_checks()
    out=[]
    for r in rows:
        out.append([str(r['table']),escape(r['method']),r['fdr'],f"{float(r['lo']):.6f}–{float(r['hi']):.6f}",
                    'Overlap' if r['overlap'] else '<b>Disjoint</b>'])
    grid=table(['Table','Method','Reported rate','Pooled interval','Rounding test'],out)
    page('ratio','Which average defines the rate?',
    'Twelve of 16 displayed rates cannot be pooled false-selection fractions for the corresponding mean counts. All 16 admit a different interpretation when each simulation receives equal weight.',
    f"""<p><a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC12145707/">2025 study · Tables 4, 5, 9 and 10</a> · <a href="{base}rate_rows.json">Synthetic examples</a> · <a href="{base}rates.py">Exact checks</a></p>
<h2>Two calculations, different weights</h2>
<p>The study defines the false selection rate near Tables 4–5 using totals across 1,000 simulations. We apply that definition also to Tables 9–10, which refer back to these measures. Assume the means summarize the same runs as the rate.</p>
<p>For a true count A and a total selected count T, pooling gives 1 − sum(A) / sum(T). It gives more weight to runs selecting more items. The average of 1 − A/T across runs instead gives each run equal weight when T is positive.</p>
<p>In Table 10 the Bidir-SW AIC row gives means 7.74 and 8.47. With rounding, pooling requires 0.085056 to 0.087316, while the printed rate is 0.0725. The gap exceeds 1.25 percentage points even at the closest endpoints.</p>
{grid}
<h2>Constructive alternative</h2><p>For each row we built a separate synthetic set of 1,000 runs with integer counts. The reported two count means, both sample SDs and the displayed false-selection rate all round correctly using a simple mean of the run-specific fractions. The examples use positive totals. They are mathematical witnesses, not recovered observations or a shared simulation.</p>
<p>Fifteen examples also match the true discovery rate if ten true items are available per run. The Table 10 Bidir-SW AIC row is the exception. Under that extra assumption, 0.7748 would imply a mean near 7.748, outside the rounding interval for 7.74. That column is excluded from the five-statistic test.</p>
<p>Overlap is necessary but does not certify joint feasibility. Please check the actual denominator, exclusions, treatment of runs with no selections and the rate-aggregation code. The comparison alone establishes no cause.</p>""")

if __name__=='__main__':
    models()
    rates()
