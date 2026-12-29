import unittest
from copy import deepcopy
from pathlib import Path
import daily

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

if __name__=='__main__':
    unittest.main()
