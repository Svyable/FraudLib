"""Local test suite for the global medicine query contract and frozen aggregate."""
from pathlib import Path
import hashlib
import json
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from global_medicine import YEARS, SCOPE, build, by_year, cover, pair, years

ROOT = Path(__file__).resolve().parent


class Contract(unittest.TestCase):
    def test_stitched_country_order(self):
        self.assertEqual(cover({'A':1,'B':2}, {'C':3,'B':2},2), {'A':1,'B':2,'C':3})

    def test_capped_missing_middle(self):
        with self.assertRaisesRegex(ValueError,'missing middle'):
            cover({'A':1,'B':2}, {'E':5,'D':4}, 2)

    def test_moving_snapshot(self):
        with self.assertRaisesRegex(ValueError,'different values'):
            cover({'A':1,'B':2}, {'C':3,'B':9}, 2)

    def test_child_counts_must_add_up(self):
        with self.assertRaisesRegex(ValueError,'year sum'):
            by_year({'count':3,'groups':[{'key':'2015','count':1}]})

    def test_impossible_numerator_rejected(self):
        with self.assertRaisesRegex(ValueError,'too large'):
            years({'2015':{'count':2}},{'2015':{'count':3}})

    def test_disallow_unmatched_flags(self):
        with patch('global_medicine.complete',side_effect=[({'A':{}},1,[]),({'B':{}},1,[])]):
            with self.assertRaisesRegex(ValueError,'unpaired'):
                pair(None,'country')

    def test_no_counts_when_source_failed(self):
        with patch('global_medicine.complete',side_effect=[({'A':{}},1,[]),ConnectionError()]):
            with self.assertRaises(ConnectionError):
                pair(None,'country')


class Snapshot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads((ROOT/'global.json').read_text())
        cls.rows = {c['country']:c for c in cls.d['countries']}

    def test_population(self):
        self.assertEqual(len(self.rows),220)
        self.assertEqual(len(self.d['countries']),220)
        self.assertEqual(sum(x['count']>0 for x in self.rows.values()),112)
        self.assertEqual(self.d['years'],YEARS)
        self.assertEqual(len(self.d['world']['fields']),42)
        refs={'World':(5716263,4987),'US':(936967,574),'CA':(136727,62),'AU':(122437,67),
              'GB':(247999,155),'IE':(19713,9),'NZ':(17041,11),'SG':(21246,16),'ZA':(26717,12)}
        for k,val in refs.items():
            x=self.d['world'] if k=='World' else self.rows[k]
            self.assertEqual((x['total'],x['count']),val)

    def test_all_strata_reconcile(self):
        known={f['id']:f['name'] for f in self.d['world']['fields']}
        for c in self.d['countries']+[self.d['world'],self.d['unknown']]:
            self.assertEqual(len(c['years']),6)
            self.assertEqual(len(c['fields']),len({s['id'] for s in c['fields']}))
            for i,k in enumerate(['total','count']):
                self.assertEqual(sum(x[i] for x in c['years']),c[k])
                self.assertEqual(sum(s[k] for s in c['fields']),c[k])
            for s in c['fields']:
                self.assertEqual(s['name'],known[s['id']])
                self.assertTrue(0<=s['count']<=s['total'] and s['total']>0)
            for n,k in c['years']:
                self.assertTrue(0<=k<=n)

    def test_query_contract(self):
        urls={r['url'] for r in self.d['receipts']}
        self.assertEqual(len(urls),len(self.d['receipts']))
        for receipt in self.d['receipts']:
            self.assertRegex(receipt['sha256'],'^[0-9a-f]{64}$')
            self.assertRegex(receipt['retrieved'],r'^2026-12-29T\d\d:\d\d:\d\dZ$')
            p=urlparse(receipt['url'])
            self.assertEqual((p.scheme,p.netloc,p.path),('https','api.openalex.org','/works'))
            q=parse_qs(p.query)
            self.assertEqual(q['include_pulled'],['true'])
            self.assertEqual(q['group_by'],[receipt['axis']])
            required=SCOPE+(',primary_topic.subfield.id:'+receipt['field'] if receipt['field'] else '')
            self.assertEqual(q['filter'],[required+(',is_retracted:true' if receipt['flags'] else '')])

    @unittest.skipUnless((ROOT/'responses').is_dir(),'optional raw source cache not installed')
    def test_digest_and_offline_rebuild(self):
        folder=ROOT/'responses'
        for r in self.d['receipts']:
            key=hashlib.sha256(r['url'].encode()).hexdigest()
            b=(folder/(key+'.json')).read_bytes()
            self.assertEqual(hashlib.sha256(b).hexdigest(),r['sha256'])
        with patch('global_medicine.subprocess.check_output',side_effect=RuntimeError('network prohibited')):
            self.assertEqual(build(folder,1),self.d)


if __name__=='__main__':
    unittest.main()
