import unittest, csv, json
from audit import partitions, analyses, risks
from curves import rows

class Tests(unittest.TestCase):
    def test_subgroup(self):
        def denom(n):
            return [{'units':'Participants','counts':[{'groupId':'A','value':str(n)}]}]
        c={'denoms':denom(103),'categories':[{'measurements':[{'groupId':'A','value':str(i)}]} for i in [0,48,55]]}
        b={'denoms':denom(368),'measures':[{'classes':[c],'paramType':'COUNT_OF_PARTICIPANTS','title':'Age, Categorical'}]}
        self.assertEqual(list(partitions(b)),[('Age, Categorical','A',103,[0,48,55])])
        c['categories'][0]['measurements']=[]
        self.assertFalse(list(partitions(b)))

    def test_method(self):
        x=dict(paramType='Hazard Ratio',paramValue='.95',ciLowerLimit='.64',ciUpperLimit='1.41',ciPctValue='95',pValue='.008')
        def reason():
            return next(analyses({'outcomeMeasures':[{'analyses':[x]}]}))[0]
        self.assertEqual(reason(),'threshold')
        x['nonInferiorityType']='NON_INFERIORITY_OR_EQUIVALENCE_LEGACY'
        self.assertFalse(reason())
        x['ciLowerLimit']='2'
        self.assertEqual(reason(),'reversed')

    def test_repeat_events(self):
        g=dict(groupId='A',numEvents=25,numAffected=5,numAtRisk=10)
        self.assertEqual(list(risks({'seriousEvents':[dict(stats=[g])]}))[0][-2:],(5,10))

    def test_ocr(self):
        self.assertEqual(rows('Arm 62 57 47 32 21 15\n0 6 12 18\n28 29 21 19'),[[62,57,47,32,21,15]])

    def test_snapshot(self):
        with open('docs/trial-risk.csv') as f:
            data=list(csv.DictReader(f))
        ids={x['nct'] for x in data}
        self.assertEqual(len(ids),len(data))
        self.assertEqual(len(ids),4465)
        self.assertEqual([sum(int(x[k]) for x in data) for k in ['nih_id','partition','risk']],[3201,4313,4464])
        linked=[x for x in data if x['core_application']]
        self.assertEqual(len(linked),3092)
        self.assertTrue(all(x['nih_id']=='1' for x in linked))
        self.assertEqual(len({p.split('@')[0] for x in linked for p in x['core_application'].split('|')}),1100)
        with open('docs/trial-figures.json') as f:
            figs=json.load(f)
        self.assertEqual(len(figs),88)
        self.assertEqual(len(set(x[0] for x in figs)),63)
        for pmc,links,url,digest,flag,seq in figs:
            self.assertTrue(set(links)<=ids and flag and len(digest)==64)
            self.assertTrue(url.startswith('https://pmc-oa-opendata.s3.amazonaws.com/'+pmc+'.1/'))
            self.assertTrue(all(v==sorted(v,reverse=True) and len(v)>=4 for v in seq))

if __name__=='__main__':
    unittest.main()
