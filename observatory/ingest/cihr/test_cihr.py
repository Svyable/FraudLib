"""Exercise reject paths without a network call or personal data."""
import unittest
from refresh import project, attach, public, parse_papers, references, newest, requested_cents

def row():
    return dict(B='202526',C='123456_1',R='Grant Program',Q='PJT',G='School',I='X',J='School',L='X',D='Surname',E='Given',AJ='Private project wording',AC='100.5',Y='2025-03-31',Z='2028-03-31',O='Project Grant',M='Private department')
def parse(agency='Canadian Institutes of Health Research',code='PJT-123456'):
    xml=f'''<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>987</PMID>
    <Article><ArticleTitle>Article</ArticleTitle><GrantList><Grant>
    <Agency>{agency}</Agency><GrantID>{code}</GrantID></Grant></GrantList></Article>
    </MedlineCitation><PubmedData><ArticleIdList><ArticleId IdType="doi">10.1234/test</ArticleId></ArticleIdList></PubmedData>
    </PubmedArticle></PubmedArticleSet>'''
    return parse_papers(xml,['987'])

class CIHR(unittest.TestCase):
    def test_skip_interim(self):
        items=[dict(name='CIHR Investments '+f,url='https://open.canada.ca/data/'+f+'.xlsx')for f in ['2025-26','2026-27 Q2','2024-25']]
        self.assertEqual(newest({'result':{'resources':items}})[0],'202526')
    def test_agency(self):
        self.assertEqual(parse('another agency'),[])
        self.assertEqual(parse()[0]['doi'],'10.1234/test')
    def test_identifier(self):
        self.assertEqual(references('PJT-123456,PJT-654321'),['123456','654321'])
        for bad in ['PJT 1234567','123456','MOP 123456','xPJT-123456','PJT-123456 and more','PJT-123456,123457']:
            self.assertEqual(references(bad),[])
    def test_shifted_recipient_and_supplement(self):
        x=row()
        for bad in [dict(x,L='X2'),dict(x,C='123456_2'),dict(x,Q='OTHER')]:
            self.assertFalse(project([(2,bad)],'202526'))
        self.assertFalse(project([(2,x),(3,x)],'202526'))
        self.assertFalse(project([(2,x),(3,dict(x,C='123456_2'))],'202526'))
    def test_avoid_duplicate(self):
        g=project([(2,row())],'202526')
        with self.assertRaises(ValueError):
            attach(g,parse()+parse(),'https://example.org/')
    def test_projection(self):
        gs=attach(project([(2,row())],'202526'),parse(),'https://example.org/')
        self.assertEqual(gs[0]['people'][0]['name'],'Given Surname')
        self.assertEqual(gs[0]['amount'],'100.50')
        clean=public(gs)
        for s in ['Given','Surname','Private','Article']:
            self.assertNotIn(s,str(clean))
        self.assertEqual(clean[0]['papers'][0]['grantTag'],'PJT-123456')
        self.assertEqual(clean[0]['id'],'123456_1')
    def test_cents(self):
        for bad in ['-1','0','NaN','.123']:
            with self.assertRaises(ValueError):
                requested_cents(bad)

if __name__=='__main__':
    unittest.main()
