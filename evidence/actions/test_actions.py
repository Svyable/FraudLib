# SPDX-License-Identifier: 0BSD
import json
import unittest
from build import render, docs

class Board(unittest.TestCase):
    def setUp(self):
        self.d = json.loads((docs/'actions.json').read_text())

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
