import unittest
from copy import deepcopy
from pathlib import Path
import daily
from tempfile import TemporaryDirectory
from unittest.mock import patch

class RefreshTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.feeds=daily.read((daily.HERE.parents[1]/'docs/network.gz').read_bytes())['feeds']

    def test_failure_keeps_last_good(self):
        before=self.feeds['cihr']
        def fail(k):
            raise TimeoutError()
        after=daily.replace('cihr',before,fail)
        self.assertEqual(after['checked'],before['checked'])
        self.assertEqual(after['grants'],before['grants'])
        self.assertEqual(after['failure'],'TimeoutError')
        self.assertNotIn('failure',before)
        self.assertNotIn('retained',daily.replace('cihr',after,lambda _:deepcopy(before)))

    def test_staged_failure_and_recovery(self):
        old=self.feeds['ukri']
        state=dict(ukri=old,cihr=self.feeds['cihr'])
        def source(key):
            if key=='ukri':
                raise TimeoutError('request body')
            return self.feeds[key]
        with TemporaryDirectory() as td:
            root=Path(td)
            with patch.object(daily,'fetch',side_effect=source):
                result=dict(daily.stage(root,k) for k in state)
            self.assertFalse((root/'ukri').exists())
            daily.apply_staged(root,result,state)
            self.assertEqual(state['ukri']['failure'],'TimeoutError')
            self.assertEqual(state['ukri']['checked'],old['checked'])
            self.assertEqual(state['ukri']['grants'],old['grants'])
            self.assertNotIn('retained',state['cihr'])
            with patch.object(daily,'fetch',return_value=old):
                daily.apply_staged(root,dict([daily.stage(root,'ukri')]),state)
            self.assertNotIn('retained',state['ukri'])
            self.assertNotIn('failure',state['ukri'])

    def test_staged_outage_stops_release(self):
        with TemporaryDirectory() as td:
            with self.assertRaisesRegex(ValueError,'all sources failed'):
                daily.apply_staged(Path(td),dict.fromkeys(daily.FEEDS,'TimeoutExpired'),
                                   self.feeds.copy())

    def test_bad_budget_and_roles(self):
        for key,val in [('amount','123.001'),('currency','GBP'),('people',[dict(id='P',name='Hidden',role='PI')])]:
            feed=deepcopy(self.feeds['cihr'])
            feed['grants'][0][key]=val
            with self.assertRaises(ValueError):daily.check('cihr',feed)

    def test_nonunique_links_and_keys(self):
        for what in ('grants','papers'):
            feed=deepcopy(self.feeds['cihr'])
            arr=feed['grants'] if what=='grants' else feed['grants'][0]['papers']
            arr.append(arr[0])
            with self.assertRaises(ValueError):daily.check('cihr',feed)

    def test_distinct_value_once(self):
        sample=self.feeds['cihr']['grants']
        found=[g for g in sample if g['id']=='178168_1']
        self.assertEqual(len(found),1)
        grant=found[0]
        self.assertEqual(grant['amount'],'999090.00')
        self.assertEqual(len(grant['papers']),3)
        self.assertEqual(grant['unit'],'Human Performance Laboratory')

    def test_partial_and_stale(self):
        old=self.feeds['rw']
        self.assertIn('retained',daily.replace('rw',old,lambda _:dict(old,asOf='2001')))
        old=self.feeds['cihr']
        self.assertIn('retained',daily.replace('cihr',old,lambda _:dict(old,grants=old['grants'][:16])))

    def test_new_amounts(self):
        for k,bad in [('eu',dict(coordinatorNet='9999999999999.00')),('kaken',dict(indirectJPY=-1))]:
            d=deepcopy(self.feeds[k])
            d['grants'][0].update(bad)
            with self.assertRaises(ValueError):
                daily.check(k,d)

    def test_publication_doi_identity(self):
        import journals
        xml=b'<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>1</PMID><Article><Journal><Title>Outlet</Title></Journal></Article></MedlineCitation><PubmedData><ArticleIdList><ArticleId IdType="doi">10.1234/A</ArticleId></ArticleIdList></PubmedData></PubmedArticle></PubmedArticleSet>'
        self.assertFalse(journals.parse(xml,{'1':'10.1234/b'}))
        self.assertEqual(journals.parse(xml,{'1':'10.1234/a'})['1']['journal'],'Outlet')

    def test_event_projection(self):
        rows=self.feeds['rw']['rows']
        self.assertTrue(all(len(r)==15 for r in rows))
        self.assertTrue(all(r[11] is None for r in rows if 'Date of Article and/or Notice Unknown' in r[9]))
        kinds={r[0]:r[5] for r in rows}
        self.assertEqual(kinds[70927],'Retraction')
        self.assertEqual(kinds[56862],'Reinstatement')
        self.assertEqual(kinds[8073],'Correction')

if __name__=='__main__':
    unittest.main()
