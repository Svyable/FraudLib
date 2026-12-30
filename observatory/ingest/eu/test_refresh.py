import csv
import io
import json
import unittest
from pathlib import Path
from zipfile import ZipFile
import refresh as eu

PROJECT=dict(id='101123456',frameworkProgramme='HORIZON',startDate='2022-03-04',endDate='2026-12-31',
             ecMaxContribution='500000,15',title='PRIVATE',acronym='TEST',status='SIGNED')
ORG=dict(projectID=PROJECT['id'], projectAcronym='TEST', role='coordinator',endOfParticipation='false',
         organisationID='999123456',name='Example University',country='EL',netEcContribution='76000,04')
PAPER=dict(projectID=PROJECT['id'],projectAcronym='TEST',isPublishedAs='Peer reviewed articles',
           journalTitle='Example Journal',issn='1234-5678',publishedYear='2023',title='PRIVATE',
           doi='https://doi.org/10.1000/EXAMPLE',id='output1')

def sample(publications=(PAPER,), orgs=(ORG,),project=PROJECT,private=False):
    b=io.BytesIO()
    with ZipFile(b,'w') as z:
        for name,rows in [
            ('euroSciVoc',[dict(projectID=project['id'],euroSciVocPath='medical and health sciences/public health')]),
            ('project',[project]),('organization',orgs),('projectPublications',publications)]:
            buf=io.StringIO()
            w=csv.DictWriter(buf,fieldnames=list(rows[0]),delimiter=';')
            w.writeheader()
            w.writerows(rows)
            z.writestr(name+'.csv',buf.getvalue().encode('utf-8-sig'))
    with ZipFile(b) as z:
        return eu.build(z,z,2026,private)[0]

class Tests(unittest.TestCase):
    def test_scope_and_amount(self):
        rows=sample()
        self.assertNotIn('PRIVATE',json.dumps(rows))
        g=rows[0]
        self.assertEqual((g['amount'],g['coordinatorNet']),('500000.15','76000.04'))
        self.assertEqual((g['orgId'],g['country'],g['countryName']),('999123456','GR','Greece'))
        self.assertEqual(g['papers'][0]['doi'],'10.1000/example')
        self.assertEqual(g['papers'][0]['year'],2023)
        self.assertEqual(sample(private=True)[0]['title'],'PRIVATE')

    def test_ambiguous_or_ineligible(self):
        self.assertFalse(sample(orgs=(ORG,ORG)))
        self.assertFalse(sample(orgs=(dict(ORG,role='participant'),)))
        self.assertFalse(sample(project=dict(PROJECT,status='TERMINATED')))
        self.assertFalse(sample([dict(PAPER,projectAcronym='OTHER')]))
        self.assertFalse(sample([dict(PAPER,projectID='999999999')]))

    def test_unsafe_joins(self):
        for doi in ('10.1101/example','10.1000/r10.1000/r','unknown'):
            self.assertFalse(sample([dict(PAPER,doi=doi)]))
        for y in ('2021','2027','unknown'):
            self.assertFalse(sample([dict(PAPER,publishedYear=y)]))
        self.assertEqual(len(sample([PAPER,PAPER])[0]['papers']),1)
        self.assertFalse(sample([PAPER,dict(PAPER,publishedYear='2024')]))

    def test_precision(self):
        for x in ('-1','4.012','nan','5 432,10'):
            with self.assertRaises(ValueError):
                eu.money(x)

    @unittest.skipUnless(Path(__file__).with_name('graph.json').exists(),'private replay')
    def test_same_projection(self):
        def view(name):
            records=json.loads(Path(__file__).with_name(name+'.json').read_text())['grants']
            return {g['id']:(g['orgId'],g['amount'],g.get('coordinatorNet'),
                    [(p['doi'],p['journal'],p['year']) for p in g['papers']]) for g in records}
        self.assertEqual(view('public'),view('graph'))
