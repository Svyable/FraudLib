"""Run with python -m unittest discover -s <this folder>."""
from pathlib import Path
from decimal import Decimal
import json,unittest
import refresh as r

ROOT=Path(__file__).resolve().parent

class Contract(unittest.TestCase):
    def test_reference(self):
        for value in ['1234567','123456','APP 1234567',' ID1234567 ','gnt1234567']:
            self.assertEqual(r.ref(value),value.strip()[-7:] if len(value.strip())>=7 else value)
    def test_no_guess(self):
        for value in ['1234567/8','12345','12345678','APP1234567 1234567','Award 1234567','U01AG123456',None]:
            self.assertIsNone(r.ref(value))
    def test_no_other_agencies(self):
        self.assertFalse(r.qualifying({'DOI':'10.13039/100000002','award':['1234567']}))
        self.assertFalse(r.qualifying({'name':'NHMRC'}))
        self.assertTrue(r.qualifying({'DOI':r.FUNDER}))
    def test_unknown_orcid(self):
        self.assertEqual(r.orcid('0000-0000-0000-0000'),'')
        self.assertEqual(r.orcid('bad'),'')
    def test_public_projection(self):
        row=dict(source_year='2024',source_file='demo.xlsx',source_row='1',lead_investigator='PRIVATE',
                 lead_investigator_orcid='',funding_scheme='Project Grants',title='PRIVATE',
                 grant_start_date='',grant_end_date='',start_year='',end_year='',
                 total_amount_awarded='100.005',administering_institution='Institution',admin_institution_ror_id='')
        x=r.project(row,'1234567',True)
        self.assertEqual(x['amount'],'100.01')
        self.assertNotIn('PRIVATE',json.dumps(x))
        self.assertEqual(x['people'][0]['id'],'NHMRC:1234567:lead')
        row['funding_scheme']='Equipment Grant'
        self.assertFalse(r.project(row,'1234567',True)['people'])
    def test_nonpositive(self):
        with self.assertRaises(ValueError):
            r.project(dict(total_amount_awarded='0'),'1234567',True)

@unittest.skipUnless((ROOT/'graph.json').exists() and (ROOT/'public.json').exists(),'private snapshot unavailable')
class Snapshot(unittest.TestCase):
    def test_public_private_agreement(self):
        a,b=[json.loads((ROOT/name).read_text()) for name in ['graph.json','public.json']]
        self.assertFalse(a['public'])
        self.assertTrue(b['public'])
        self.assertEqual(a['sources'],b['sources'])
        self.assertEqual(a['stats'],b['stats'])
        for x,y in zip(a['grants'],b['grants'],strict=True):
            self.assertEqual({k:v for k,v in x.items() if k not in ('people','title')},
                             {k:v for k,v in y.items() if k not in ('people','title')})
            self.assertEqual(len(x['people']),len(y['people']))
            self.assertTrue(all(not p['name'] and not p['orcid'] for p in y['people']))
    def test_source_joins_and_amounts(self):
        data=json.loads((ROOT/'graph.json').read_text())
        grants=data['grants']
        self.assertEqual(len(grants),1827)
        self.assertEqual(len({g['id'] for g in grants}),1827)
        self.assertEqual(sum(Decimal(g['amount'])for g in grants),Decimal('2871560126.29'))
        self.assertEqual(len({p['doi'] for g in grants for p in g['papers']}),1979)
        self.assertEqual(sum(len(g['papers']) for g in grants),3025)
        self.assertTrue(all(g['papers'] and g['currency']=='AUD' for g in grants))
        self.assertTrue(all(r.ref(p['award'])==g['id'] for g in grants for p in g['papers']))
        self.assertEqual(sum(bool(p['orcid']) for g in grants for p in g['people']),34)
        for src in data['sources']:
            self.assertEqual(r.digest((ROOT/'live'/src['file']).read_bytes()),src['sha256'])
    def test_registry_observations(self):
        rows=json.loads((ROOT/'checks/registry.json').read_text())
        self.assertEqual({z['id']:z['registryMinusRound'] for z in rows if 'registry' in z},
                         {'1127060':'80854.75','1196900':'0.00'})
if __name__=='__main__':
    unittest.main()
