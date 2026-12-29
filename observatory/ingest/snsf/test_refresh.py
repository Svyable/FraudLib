import json
from pathlib import Path
import unittest

import refresh as r

ROOT = Path(__file__).resolve().parent

def paper(**kwargs):
    sample=dict(Type='Review article', Year='2025', State='Published', PeerReviewStatus='peer-reviewed',
                DOI='https://doi.org/10.5555/EXAMPLE', Title='PRIVATE', PublicationTitle='Research')
    return dict(GrantNumber='123',**{'ScientificPublication_'+k:v for k,v in (sample|kwargs).items()})

def grant(**kwargs):
    a=dict(GrantNumber='123',TitleEnglish='PRIVATE',MainFieldOfResearch_LevelA='Health Sciences',
           InstituteCountry='Switzerland',FundingInstrumentLevel1='Projects',CallDecisionYear='2020',
           ResearchInstitution='A University',AmountGrantedAllSets='123.45', Institute='PRIVATE laboratory',
           EffectiveGrantStartDate='2021-01-01',EffectiveGrantEndDate='2025-10-01',
           MainFieldOfResearch_LevelB='Epidemiology',ResponsibleApplicantName='PRIVATE')
    return r.award(a|kwargs,2026)

class TestProjection(unittest.TestCase):
    def test_url_and_doi(self):
        p=r.article(paper(),2026,'2021-01-01')
        self.assertEqual((p['grantTag'],p['doi'],p['journal'],p['year']),('123','10.5555/example','Research',2025))

    def test_exclusions(self):
        for kw in [dict(DOI='bad'),dict(PeerReviewStatus='not peer-reviewed'),dict(State='Accepted'),
                   dict(Year='2023'),dict(Year='2027'),dict(Type='Book')]:
            self.assertIsNone(r.article(paper(**kw),2026,'2021-01-01'))
        self.assertIsNone(r.article(paper(),2026,'2026-01-01'))

    def test_amount(self):
        self.assertEqual(grant()['amount'],'123.45')
        self.assertIsNone(grant(AmountGrantedAllSets='0'))
        with self.assertRaises(ValueError):grant(AmountGrantedAllSets='1.001')

    def test_scope(self):
        self.assertIsNone(grant(InstituteCountry='France'))
        self.assertIsNone(grant(FundingInstrumentLevel1='Science communication'))
        self.assertIsNone(grant(MainFieldOfResearch_LevelA='Biological Sciences'))
        self.assertIsNone(grant(ResearchInstitution=''))

    def test_public_slots(self):
        g=grant()
        g.pop('lead')
        g['papers']=[r.article(paper(),2026,'2021-01-01')]
        g['people']=[dict(id='54321',name='PRIVATE',role='Co-applicant',orcid='PRIVATE')]
        p=r.project([g,dict(g,id='456')])
        self.assertNotIn('PRIVATE',json.dumps(p))
        self.assertNotIn('54321',json.dumps(p))
        self.assertEqual(p[0]['people'][0]['id'],p[1]['people'][0]['id'])

@unittest.skipUnless((ROOT/'graph.json').exists() and (ROOT/'public.json').exists(),'Private replay only')
class TestSnapshot(unittest.TestCase):
    def test_equivalence(self):
        public=json.loads((ROOT/'public.json').read_text())
        private=json.loads((ROOT/'graph.json').read_text())
        self.assertEqual(public['grants'],r.project(private['grants']))
        self.assertEqual([x['sha256'] for x in public['receipts']],[x['sha256'] for x in private['receipts']])
        self.assertTrue(all(p['grantTag']==g['id'] for g in public['grants'] for p in g['papers']))

if __name__=='__main__':
    unittest.main()
