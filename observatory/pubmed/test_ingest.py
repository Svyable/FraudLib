import gzip
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import ingest as src
from replay import Index, WIDTH

D = ['2026-01-01','2026-01-02','2026-01-02','2026-01-17']


def fixture(n, pairs):
    return src.encode(b''.join(src.EVENT.pack(*p) for p in pairs),
                      dict(file=src.name(n), date=D[n-1], md5='3'*32, sha256='b'*64,
                           deletes=sum(m==0 for _,m in pairs), books=sum(m==2048 for _,m in pairs),
                           articles=sum(bool(m&1) for _,m in pairs), within=0, outside=0, context=0))


class TestIngest(unittest.TestCase):
    def test_plan(self):
        self.assertEqual(src.listing('<a>pubmed26n1335.xml.gz</a> 2026-02-05 12:31'),{1335:'2026-02-05'})
        baseline=dict.fromkeys(range(1,1335),D[0])
        self.assertEqual(len(src.plan(baseline,{1335:D[1],1336:D[1]})),1336)
        with self.assertRaises(ValueError):
            src.plan(baseline,{1336:D[1]})
        del baseline[899]
        with self.assertRaises(ValueError):
            src.plan(baseline,{1335:D[1]})

    def test_apply(self):
        parts=[fixture(1, [(10,7),(20,9),(WIDTH,2048)]),fixture(2,[(10,1),(20,0),(99,0)]),
               fixture(3,[(20,33),(10,0)]),fixture(4,[(10,9),(WIDTH,0)])]
        def read(n):
            return parts[n-1]
        a=Index()
        a.replay(D,read,1)
        self.assertEqual([t['through'] for t in a.checkpoints],[1,3,4])
        self.assertEqual([t['active'] for t in a.checkpoints],[3,2,2])
        self.assertEqual(a.summary()['roles']['corrected'],1)
        self.assertEqual(a.summary()['roles']['retracted'],1)
        self.assertEqual(a.summary()['abstracts'],0)
        self.assertEqual(a.summary()['events']['deletes'],4)
        self.assertEqual(a.summary()['events']['removed'],3)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)
            a.save(path)
            raw=gzip.decompress((path/'0.gz').read_bytes())
            self.assertEqual(int.from_bytes(raw[20:22],'little'),9)
            self.assertEqual(json.loads((path/'coverage.json').read_text())['latest'],a.summary())
        with self.assertRaises(ValueError):
            Index().replay(D[:2],read,1,a.receipts)
        parts[0]=fixture(1,[(12,7)])
        with self.assertRaises(ValueError):
            Index().replay(D,read,1,a.receipts)
        with self.assertRaises(ValueError):
            Index().replay(D,lambda _:read(1),1)
        parts[0]=fixture(1,[(12,5)])
        with self.assertRaises(ValueError):
            Index().replay(D,read,1)
        broken=gzip.decompress(read(3))
        with self.assertRaises(ValueError):
            src.decode(gzip.compress(broken[:-1]+b'x'),3)

    def test_stream(self):
        with tempfile.TemporaryDirectory() as td:
            exe=Path(td)/'stream'
            source=Path(td)/'fixture.xml.gz'
            subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror',
                            str(src.HERE/'stream.cpp'),'-lexpat','-lz','-o',exe],check=True)
            source.write_bytes(gzip.compress(b"""<PubmedArticleSet>
            <PubmedArticle><MedlineCitation><PMID>11</PMID><Article>
            <Abstract><AbstractText>1/<b>8</b> (20%)</AbstractText>
            <AbstractText>1 of 8 (12%)</AbstractText></Abstract>
            <PublicationTypeList><PublicationType>Retracted Publication</PublicationType></PublicationTypeList>
            </Article><CommentsCorrectionsList><CommentsCorrections RefType="ErratumIn">
            <PMID>211</PMID></CommentsCorrections></CommentsCorrectionsList></MedlineCitation>
            <PubmedData><ReferenceList><Reference><PMID>888</PMID></Reference></ReferenceList></PubmedData>
            </PubmedArticle><PubmedArticle><MedlineCitation><PMID>12</PMID><Article/>
            </MedlineCitation></PubmedArticle><PubmedBookArticle><BookDocument><PMID>15</PMID>
            </BookDocument></PubmedBookArticle><DeleteCitation><PMID>11</PMID><PMID>33</PMID></DeleteCitation>
            </PubmedArticleSet>"""))
            data,counts=src.project_file(exe,source)
            self.assertEqual(counts,dict(articles=2,books=1,deletes=2,context=0,within=1,outside=1))
            self.assertEqual(list(src.EVENT.iter_unpack(data)),[(11,47),(12,1),(15,2048),(11,0),(33,0)])
            self.assertNotIn(b'20%',data)
            source.write_bytes(source.read_bytes()[:-8])
            with self.assertRaises(ValueError):
                src.project_file(exe,source)


if __name__=='__main__':
    unittest.main()
