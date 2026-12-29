"""Offline contract tests. Run with python3 -m unittest discover -s <this directory>."""
import json
from pathlib import Path
import unittest
from decimal import Decimal
import refresh as r


def fixture():
    i='12345678-1111-2222-3333-123456789abc'
    o='12345678-1111-2222-3333-123456789def'
    ref='MR/X000001/1'
    a={'id':i,'grantRefNumber':ref,'leadPersonId':i,'leadPersonRole':'FELLOW',
       'fundingOrgName':'MRC','totalGrantValue':Decimal('123.045'),
       'projectTitle':'Test','projectStatus':'Closed','grantCategory':'Fellowship',
       'leadOrgId':o,'leadOrgName':'Institution','startDate':'2012-01-01',
       'endDate':'2020-01-01','financeAwardId':ref}
    record={'awardListItem':a,'links':[
        {'entityLink':{'rel':'LEAD_RO'},'organisationListItem':{'id':o}},
        {'entityLink':{'rel':'FELLOW'},'personListItem':{'id':i,'personName':{'preferredName':'Test fixture'}}}]}
    detail={'awardId':i,'grantRefNumber':ref,'publicationDetail':{'DOI':'10.1001/TEST','PMID':'123'},
            'outcomeListItem':{'type':'publication','title':'Test title','id':o,
                'publicationListItem':{'publicationType':'Journal Article'}}}
    return a,record,{'award':a,'outcomeDetails':[detail]}


class Contract(unittest.TestCase):
    def test_total(self):
        x=r.process(*fixture(),['sample'])
        self.assertEqual(x['amount'],'123.05')
        self.assertEqual(x['amountRaw'],'123.045')
        self.assertEqual(x['papers'][0]['doi'],'10.1001/test')

    def test_wrong_parent(self):
        a,b,c=fixture()
        c['outcomeDetails'][0]['grantRefNumber']='MR/X000002/1'
        with self.assertRaises(ValueError):
            r.process(a,b,c,['sample'])

    def test_bad_currency_source(self):
        a,b,c=fixture()
        a['totalGrantValue']=-3
        with self.assertRaises(ValueError):
            r.process(a,b,c,['sample'])

    def test_duplicate(self):
        a,b,c=fixture()
        c['outcomeDetails']*=2
        x=r.process(a,b,c,['sample'])
        self.assertEqual(len(x['papers']),1)
        with self.assertRaises(ValueError):
            r.validate([x,x])

    def test_reject_conflict(self):
        a,b,c=fixture()
        d=c['outcomeDetails'][0]
        c['outcomeDetails'].append(dict(d,publicationDetail={'DOI':'10.1001/test','PMID':'124'}))
        with self.assertRaises(ValueError):
            r.process(a,b,c,['sample'])

    def test_role_and_title_projection(self):
        x=r.process(*fixture(),['sample'])
        p=r.project({'grants':[x]})
        role=p['grants'][0]['people'][0]
        self.assertEqual(set(role),{'id','name','role','lead'})
        self.assertEqual(role['name'],'UKRI-role-0001')
        self.assertNotIn('Test',json.dumps(p))

    def test_missing_lead(self):
        a,b,c=fixture()
        b['links'].pop()
        with self.assertRaises(ValueError):
            r.process(a,b,c,['sample'])

    def test_short_page(self):
        with self.assertRaises(ValueError):
            r.select({'paging':{'page':1,'size':100,'totalSize':120},'awardList':[]},8)

    def test_missing_outcome_id(self):
        a,b,c=fixture()
        c['outcomeDetails'][0]['publicationDetail']['DOI']='malformed'
        x=r.process(a,b,c,['sample'])
        self.assertEqual(x['papers'],[])
        self.assertEqual(x['excludedOutputs'],{'noValidDOI':1})


root=Path(__file__).parent


@unittest.skipUnless((root/'graph.json').exists() and (root/'public.json').exists(),'Requires frozen private edition')
class Frozen(unittest.TestCase):
    def test_frozen_graph(self):
        frozen=json.loads((root/'graph.json').read_text())
        a=frozen['grants']
        r.validate(a)
        pubs=[p for x in a for p in x['papers']]
        self.assertEqual(len(a),32)
        self.assertEqual(len({x['orgId']for x in a}),14)
        self.assertEqual(len({x['id'] for g in a for x in g['people']}),105)
        self.assertEqual((len(pubs),len({p['doi']for p in pubs})),(682,675))
        self.assertEqual(sum(Decimal(x['amount'])for x in a),Decimal('59058117.02'))
        self.assertEqual(len({z['url'] for z in frozen['receipts']}),68)
        p=(root/'public.json').read_text()
        self.assertEqual(r.project(frozen),json.loads(p))
        for g in a:
            for i in g['people']:
                self.assertNotIn(i['id'],p)
                self.assertNotIn(i['name'],p)
if __name__=='__main__':
    unittest.main()
