import hashlib
import tempfile
import unittest
from fractions import Fraction
from scan import (Path, check, extract, report, reduce_file, capture, events, gzip, json)


class Screen(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual(check(1, 8, '12'), 'within')
        self.assertEqual(check(1, 8, '13'), 'within')
        self.assertEqual(check(1, 8, '12.0'), 'outside')
        self.assertEqual(check(0, 0, '0'), 'context')
        for n in range(1, 45):
            for a in range(n+1):
                for d in range(3):
                    p = f'{a*100/n:.{d}f}'
                    expected = abs(Fraction(a*100, n)-Fraction(p)) <= Fraction(1, 2*10**d)
                    self.assertEqual(check(a, n, p), 'within' if expected else 'outside')

    def test_patterns(self):
        text = '1,200 of the 2,400 (50%), 13·1% (1/8), 2025/26 (40%) and 4/5 mg'
        self.assertEqual([h[1:] for h in sorted(extract(text))], [
            [1200,2400,'50','within'], [1,8,'13.1','outside'], [2025,26,'40','context']])
        for s in ['1.2/3 (40%)', '1/2 (~50%)', '1/2 (50–60%)', '-1/3 (33%)']:
            self.assertFalse(list(extract(s)))

    def test_xml(self):
        with tempfile.TemporaryDirectory() as t:
            name = 'pubmed26n0001.xml.gz'
            p = Path(t)/name
            p.write_bytes(gzip.compress(b"""<PubmedArticleSet>
            <PubmedArticle><MedlineCitation><PMID>11</PMID><Article>
            <Abstract><AbstractText>1/<b>8</b> (20%)</AbstractText></Abstract>
            <PublicationTypeList><PublicationType>Retracted Publication</PublicationType></PublicationTypeList>
            </Article><CommentsCorrectionsList><CommentsCorrections RefType="RetractionIn">
            <PMID>22</PMID></CommentsCorrections></CommentsCorrectionsList>
            </MedlineCitation></PubmedArticle><DeleteCitation><PMID>11</PMID><PMID>33</PMID></DeleteCitation>
            </PubmedArticleSet>"""))
            md5 = hashlib.md5(p.read_bytes()).hexdigest()
            (Path(t)/(name+'.md5')).write_text(f'MD5({name})= {md5}')
            self.assertEqual(capture(Path(t),name)['md5'],md5)
            r,d,e = events(p)
            public = report([r])
            self.assertEqual(public['flags'],{'retracted':1})
            self.assertEqual(public['notices'][0][-1],[['retracted','22']])
            self.assertEqual(public['tests'],{'outside':1})
            self.assertNotIn('20%', json.dumps(public))
            rows = {}
            counts = reduce_file(rows,[r,r,d,e])
            self.assertEqual((counts['replaced'],counts['removed'],counts['deletions']), (1,1,2))
            self.assertFalse(rows)
            p.write_bytes(b'bad')
            with self.assertRaises(ValueError):
                capture(Path(t),name)


if __name__ == '__main__':
    unittest.main()
