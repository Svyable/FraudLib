"""Offline controls. Frozen dataset checks run only when the private companion is present."""
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
import refresh as r

HERE=Path(__file__).resolve().parent
MONEY='<h5>¥1,300 (Direct Cost: ¥1,000、Indirect Cost: ¥300)</h5>Fiscal Year 2021: ¥1,300 (Direct Cost: ¥1,000、Indirect Cost: ¥300)<br/>'
PRODUCT='''<div class="col-sm-12 accordion"><h4>[Journal Article] private paper<span class="pull-right year">2023</span></h4>
<h5>Journal Title</h5><div><p>Journal</p></div><a href="https://doi.org/10.1234/ABC">10.1234/ABC</a></div>'''
PROJECT='''<h1>private title</h1><table class="summary-table">
<tr><th>Project/Area Number</th><td>21K00001</td></tr>
<tr><th>Research Institution</th><td><a href="ref">University</a></td></tr>
<tr><th>Principal Investigator</th><td><h4><span><a href="https://nrid.nii.ac.jp/en/nrid/1000099999999/">private investigator</a></span> Uni, Dept, role (99999999)</h4></td></tr>
<tr><th>Project Period (FY)</th><td>2021-04-01 – 2022-03-31</td></tr>
<tr><th>Budget Amount</th><td>'''+MONEY+'</td></tr></table>'+PRODUCT

class Tests(unittest.TestCase):
    def test_exact_reference(self):
        raw=''.join('<Grant><GrantID>'+v+'</GrantID><Agency>JSPS KAKENHI</Agency></Grant>'
          for v in ['JP21K00001','21H00002','21K00003 and 21K00004','21K00005extra','JP123'])
        raw+='<Grant><GrantID>21K00006</GrantID><Agency>Another funder</Agency></Grant>'
        t=ET.fromstring('<X><MedlineCitation><Article><GrantList>'+raw+'</GrantList></Article></MedlineCitation></X>')
        self.assertEqual(list(r.references(t)),['21K00001','21H00002'])

    def test_short_batch(self):
        with self.assertRaises(ValueError):r.pubmed(b'<PubmedArticleSet/>',['1'])

    def test_budget(self):
        self.assertEqual(r.budget(MONEY),[1300,1000,300])
        with self.assertRaisesRegex(ValueError,'budget components'):
            r.budget(MONEY.replace('¥1,000','¥1,001'))
        with self.assertRaisesRegex(ValueError,'annual totals'):
            r.budget(MONEY.replace('1,300','1,400',1).replace('1,000','1,100',1))

    def test_wrong_id(self):
        with self.assertRaisesRegex(ValueError,'project mismatch'):r.project('21K00002',PROJECT.encode(),{})

    def test_alternate_project(self):
        text=PROJECT.replace('</table>','<tr><th>Project/Area Number (Other)</th><td>20K00011</td></tr></table>')
        self.assertIsNone(r.project('21K00001',text.encode(),{})[0])

    def test_blank_or_multiple_institutions(self):
        text=PROJECT.replace('</a></td>','</a><a href="x">other</a></td>')
        self.assertIsNone(r.project('21K00001',text.encode(),{})[0])

    def test_project_output_and_dedup(self):
        d='10.1234/abc'
        refs={d:dict(doi=d,pmid='4',source='PubMed GrantList')}
        g,_=r.project('21K00001',PROJECT.encode(),refs)
        self.assertEqual(g['unit'],'Dept')
        self.assertEqual(len(g['papers']),1)
        self.assertEqual(g['papers'][0]['source'],'PubMed GrantList + KAKEN journal output')
        self.assertEqual(refs[d]['source'],'PubMed GrantList')

    def test_public(self):
        g,_=r.project('21K00001',PROJECT.encode(),{})
        x=r.public(dict(grants=[g]))
        self.assertNotIn('private',json.dumps(x))
        self.assertNotIn('99999999',json.dumps(x))
        self.assertEqual(x['grants'][0]['papers'][0]['journal'],'Journal')
        self.assertEqual(x['grants'][0]['papers'][0]['year'],'2023')

    @unittest.skipUnless((HERE/'graph.json').exists() and (HERE/'public.json').exists(),'private snapshot absent')
    def test_frozen(self):
        data=json.loads((HERE/'graph.json').read_bytes())
        self.assertEqual(r.public(data),json.loads((HERE/'public.json').read_bytes()))
        self.assertEqual(len(data['receipts']),46)
        rows=data['grants']
        self.assertEqual(len({g['id'] for g in rows}),32)
        self.assertEqual(sum(g['directJPY']+g['indirectJPY'] for g in rows),204620000)
        self.assertEqual(sum(len(g['papers']) for g in rows),137)
        self.assertEqual(len({p['doi'] for g in rows for p in g['papers']}),125)
        self.assertTrue(all(len(g['papers'])==len({p['doi'] for p in g['papers']}) for g in rows))

if __name__=='__main__':
    unittest.main()
