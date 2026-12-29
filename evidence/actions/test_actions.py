# SPDX-License-Identifier: 0BSD
import json
import unittest
from build import render, docs

class Board(unittest.TestCase):
    def setUp(self):
        self.d = json.loads((docs/'actions.json').read_text())

    def test_complementary_coverage(self):
        d = json.loads((docs/'trace.json').read_text())
        r = d['pubmed']
        linked = {i for i in r['38854442']['CommentOn']
                  if any(i in r[j]['RetractionOf'] for j in r[i].get('RetractionIn', []))}
        keyed = {i for i, ids in d['catalogHits'].items() if ids}
        self.assertEqual(linked, {'23448245'})
        self.assertEqual(keyed, {'16116342'})
        self.assertEqual(linked | keyed, set(d['noticeDOIs']))
        self.assertEqual(r['40178493']['doi'], d['noticeDOIs']['23448245'])
        self.assertTrue((linked | keyed).isdisjoint(
            p['pmid'] for g in self.d['groups'] for p in g['papers']))

    def test_scope(self):
        s = render(self.d)
        self.assertEqual(s.count('class="paper"'), 9)
        self.assertEqual(s.count('Partial code only'), 1)
        self.assertIn('22237628', s)
        self.assertIn('Editor’s note', s)
        self.assertNotIn('25210033', s)  # referenced outside the action

    def test_wrong_direction(self):
        self.d['records']['35264576']['RetractionOf'] = ['22237628']
        with self.assertRaises(ValueError):
            render(self.d)

    def test_duplicate(self):
        group = self.d['groups'][0]
        group['papers'].append(group['papers'][0])
        with self.assertRaises(ValueError):
            render(self.d)

    def test_unrelated_federal_link(self):
        self.d['records']['34565929']['CommentOn'] = []
        with self.assertRaises(ValueError):
            render(self.d)

if __name__ == '__main__':
    unittest.main()
