# SPDX-License-Identifier: 0BSD
from unittest import TestCase
from unittest.mock import patch

import build


def row(i, a='1', n='2', kind='Retraction'):
    return [i, f'10.1234/a{i}', a, f'10.1234/n{i}', n, kind, '2026-09-01',
            [], [], [], 'Example journal', 2026, 'Example publisher', [], []]


def index(a, n):
    return {0: b'\0\0' + a.to_bytes(2, 'little') + n.to_bytes(2, 'little')}


def project(rows, before=None, after=None, held=None):
    feed = dict(rows=rows, allRecords=len(rows), asOf='2026-12-30')
    blocks = [before or index(9, 17), after or index(9, 17)]
    with patch.object(build.links, 'check', return_value={'checks': {}}) as checker:
        out = build.reconcile(feed, held or set(), blocks)[0]
    return out, checker.call_args[0][0]


class BoardTests(TestCase):
    def test_doi_identity(self):
        pair = ['10.1010/a'], ['10.1010/n']
        self.assertEqual(build.identity('10.1010/A', '10.1010/n', pair), 'same')
        self.assertEqual(build.identity('', '10.1010/n', pair), 'missing')
        self.assertEqual(build.identity('', '10.1010/z', pair), 'different')
        self.assertEqual(build.identity('10.1010/a', '10.1010/n', None), 'unchecked')
        self.assertEqual(build.identity('10.1010/a', '10.1010/n', [[], []]), 'missing')
        self.assertEqual(build.identity('10.1010/a', '10.1010/n', [pair[0], pair[1]+['10.1010/q']]), 'different')

    def test_partition_and_no_joins(self):
        rows = [row(1), row(2, kind='Reinstatement'), row(3, n=''),
                row(4, n='3'), row(5, kind='Correction'), row(6, a='2'),
                row(7), row(8), row(9, a='5'), row(10)]
        rows[7][1] = rows[8][1]
        rows[9][1] = rows[9][3]
        out, triples = project(rows, held={7})
        stats = build.tally(out)
        self.assertEqual(stats['buckets'], dict(hold=5, missing=1, restore=1, absent=1, partial=1, match=1))
        self.assertEqual(len(triples), 3)
        self.assertEqual(stats['linked'], 0)
        self.assertEqual(stats['tested'], 3)
        self.assertEqual(stats['changed'], 0)

    def test_mask_order_and_turnover(self):
        for kind, bit in build.BIT.items():
            record = row(1, kind=kind)
            good = index(1+bit, 1+2*bit)
            backwards = index(1+2*bit, 1+bit)
            out, _ = project([record], good, backwards)
            self.assertEqual(build.tally(out)['lost'], 1)
            self.assertEqual(out[0]['after'], 0)
            out, _ = project([record], backwards, good)
            self.assertEqual(build.tally(out)['gained'], 1)
            self.assertEqual(out[0]['after'], 3)
            for old, new in [(0, 1), (2048, 1)]:
                out, _ = project([record], index(old, 1), index(new, 1))
                self.assertEqual((out[0]['before'], out[0]['after']), (4, 0))

    def test_no_stale_marks_and_unknown_dates(self):
        first = row(1)
        first[9] = ['Date of Article and/or Notice Unknown']
        out, _ = project([first, row(2)])
        self.assertEqual([r['id'] for r in out], [2, 1])
        self.assertEqual(out[1]['date'], '')
        new, _ = project([first], after=index(9, 1))
        self.assertNotEqual(out[1]['fingerprint'], new[0]['fingerprint'])
        same, _ = project([first], before=index(1, 1))
        self.assertEqual(out[1]['fingerprint'], same[0]['fingerprint'])

    def test_duplicate_and_unexpected(self):
        for rows in [[row(1), row(1)], [row(2, kind='Unknown')], []]:
            with self.assertRaises(ValueError):
                project(rows)

    def test_history_is_daily_bounded_and_nonregressing(self):
        stats = build.tally(project([row(1)])[0])
        warnings = []
        def append(records, day, n):
            return build.history({'history': records}, day, {'asOf':'2026-11-01'},
                                 {'through':n}, stats, warnings)
        first = append([], '2026-12-01', 1781)
        same = append(first, '2026-12-01', 1782)
        self.assertEqual(len(same), 1)
        self.assertEqual(same[-1]['through'], 1782)
        self.assertEqual(append(same, '2026-12-02', 1781), same)
        self.assertTrue(warnings)
        self.assertEqual(len(append(same * 90, '2026-12-03', 1783)), 90)
