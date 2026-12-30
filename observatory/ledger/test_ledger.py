"""Structural checks on the audit, the authority counts and the measures. Standard library only."""
import importlib.util
import json
import re
import unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location('ledger_build', HERE / 'build.py')
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
load = lambda p: json.loads((ROOT / p).read_text())
FIND, SRC = load('observatory/ledger/findings.json'), load('observatory/ledger/sources.json')
AUTH = load('observatory/authorities/counts.json')
DATA = b.build()
M = DATA['measures']


class Findings(unittest.TestCase):
    def test_every_entry_is_complete(self):
        rows = FIND['findings']
        self.assertEqual([x['id'] for x in rows], ['FL-A%02d' % (i + 1) for i in range(len(rows))])
        for x in rows:
            for k in ('page', 'item', 'claim', 'basis', 'explanation', 'why'):
                self.assertTrue(x[k].strip(), (x['id'], k))
            self.assertIn(x['decision'], FIND['decisions'])
            self.assertIn(x['status'], FIND['statuses'])
            self.assertIn(x['replay'], FIND['replays'])
            self.assertIn(x['confirmed'], FIND['confirmations'])
            for page in [x['page'], *x.get('alsoOn', [])]:
                self.assertTrue((ROOT / 'docs' / page).exists(), page)

    def test_words_that_need_an_authority(self):
        official = re.compile(r'fraud|fabricat|falsif|misconduct|manipulat', re.I)
        for x in FIND['findings']:
            if x['status'] != 'official':
                self.assertIsNone(official.search(x['claim'] + x['why'].replace('FraudLib', '')), x['id'])
            self.assertIsNone(re.search(r'et al|\bDr\b', json.dumps(x)), x['id'])

    def test_only_an_authority_makes_a_finding_official(self):
        for x in FIND['findings']:
            self.assertEqual(x['status'] == 'official', x['confirmed'] == 'authority', x['id'])
            if x['confirmed'] != 'none':
                self.assertTrue(x['confirmedNote'], x['id'])

    def test_every_page_is_accounted_for(self):
        seen = {p for x in FIND['findings'] for p in [x['page'], *x.get('alsoOn', [])]}
        seen |= {p for group in FIND['pagesWithoutFindings'].values() for p in group}
        pages = {str(p.relative_to(ROOT / 'docs')) for p in (ROOT / 'docs').rglob('*.html')}
        self.assertFalse(seen - pages)
        if pages - seen:
            print('Pages not yet audited:', ', '.join(sorted(pages - seen)))


class Sources(unittest.TestCase):
    def test_inventory(self):
        ids = [x['id'] for x in SRC['sources']]
        self.assertEqual(len(ids), len(set(ids)))
        for x in SRC['sources']:
            self.assertIn(x['status'], SRC['statuses'])
            self.assertIn(x['kind'], SRC['kinds'])
            self.assertTrue(x['gap'] and x['holds'], x['id'])
            self.assertTrue(x['url'].startswith('https://'), x['id'])

    def test_authority_rows(self):
        for body in AUTH['bodies']:
            spans = [(r['start'], r['end']) for r in body['rows']]
            self.assertEqual(spans, sorted(spans))
            self.assertTrue(all(a[1] < c[0] for a, c in zip(spans, spans[1:])), body['id'])
            for r in body['rows']:
                self.assertTrue(r['url'].startswith('https://') and r['page'], (body['id'], r['period']))
                if body['use'] == 'outcomes':
                    self.assertEqual(r['closed'], r['finding'] + r['noFinding'] + r['other'], (body['id'], r['period']))


class Measures(unittest.TestCase):
    def test_interval(self):
        # Newcombe (1998), 81 of 263: 0.2553 to 0.3662. 0 of 20: 0 to 0.1611.
        self.assertEqual(b.wilson(81, 263), [0.2553, 0.3662])
        self.assertEqual(b.wilson(0, 20), [0.0, 0.1611])
        self.assertIsNone(b.wilson(0, 0))

    def test_delay_bounds(self):
        row = [0] * 12
        row[6], row[9], row[11] = '2020-07-01', [], 2019
        self.assertEqual(b.delay(row), (183, 547))
        row[11] = 2020
        self.assertEqual(b.delay(row), (0, 182))
        row[11] = 2021
        self.assertIsNone(b.delay(row))
        row[9], row[11] = [b.UNDATED], 2019
        self.assertIsNone(b.delay(row))

    def test_stated(self):
        row = [0] * 12
        for reasons, want in (([], True), ([b.UNREAD], None), (['Notice - Lack of'], False), ([b.UNREAD, 'Notice - Lack of'], False)):
            row[9] = reasons
            self.assertIs(b.stated(row), want)

    def test_places(self):
        rows = [dict(interval=x) for x in ([.8, .9], [.85, .95], [.1, .2])]
        self.assertEqual(b.places(rows), [[1, 2], [1, 2], [3, 3]])

    def test_notice_totals(self):
        s = M['speed']['all']
        self.assertEqual(s['notices'], M['official']['all']['Retraction'])
        self.assertEqual(s['read'] + s['unread'], s['notices'])
        for kind, rows in M['speed']['groups'].items():
            for x in rows:
                self.assertLessEqual(x['stated'], x['read'])
                self.assertGreaterEqual(x['read'], b.MIN_RETRACTIONS)
                if x['delay']:
                    self.assertLessEqual(x['delay'][0], x['delay'][1])
            self.assertEqual(kind == 'journal', all('places' in x for x in rows))

    def test_concerns_agree_with_the_recovery_study(self):
        got = {h: (w['followed'], w['retracted']) for h, w in M['resolved']['all']['windows'].items()}
        self.assertEqual(got, {'365': (3323, 952), '730': (3238, 1383), '1095': (2900, 1488)})
        for w in M['resolved']['all']['windows'].values():
            self.assertGreaterEqual(w['resolved'], w['retracted'])

    def test_no_combined_score_and_no_country_places(self):
        text = json.dumps(M)
        self.assertNotRegex(text, r'"(score|rank|overall)"')
        for kind in ('country', 'field'):
            self.assertTrue(all('places' not in x for x in M['speed']['groups'][kind]))

    def test_confirmation_classes_add_up(self):
        c = M['confirmed']
        self.assertEqual(sum(c['byClass'].values()), c['total'])
        self.assertLessEqual(c['strict'], c['broad'])
        self.assertEqual(c['byClass'].get('authority', 0), 0)

    def test_credit_totals(self):
        r = M['reviewers']
        self.assertEqual(sum(x['total'] for x in r['people']), r['items'])
        self.assertEqual((r['secondReaders'], r['reuse']), (0, 0))


if __name__ == '__main__':
    unittest.main()
