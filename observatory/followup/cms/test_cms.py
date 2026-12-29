"""Offline checks of the exact-ID collector and published margins."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import collect
from verify import compute, public


def page(ids, count):
    rows = [{
        'record_id': str(1 + i), 'program_year': '2023',
        collect.TRIAL_FIELD: ids[0], 'total_amount_of_payment_usdollars': '42.57',
        'covered_recipient_type': 'Synthetic class', 'payment_publication_date': collect.RELEASE,
        collect.PAYER_FIELD+'name': 'Synthetic payer', collect.PAYER_FIELD+'id': '999',
    } for i in range(count)]
    q = dict(conditions=[dict(property=collect.TRIAL_FIELD, operator='in', value=ids)],
             offset=0, properties=collect.FIELDS, limit=500, results=True, count=True)
    return dict(query=q, count=count, results=rows)


class Projection(unittest.TestCase):
    def test_high_precision_rejected(self):
        data = page(['mock'], 1)
        data['results'][0]['total_amount_of_payment_usdollars'] = '4.571'
        with self.assertRaises(ValueError):
            collect.project(data, 2023, ['mock'], 0)

    def test_mismatched_trial(self):
        data = page(['mock'], 1)
        data['results'][0][collect.TRIAL_FIELD] = 'mock-uncertain'
        with self.assertRaises(ValueError):
            collect.project(data, 2023, ['mock'], 0)

    def test_wrong_year(self):
        with self.assertRaises(ValueError):
            collect.project(page(['mock'], 1), 2022, ['mock'], 0)

    def test_truncated_page(self):
        data = page(['mock'], 1)
        data['count'] = 2
        with self.assertRaises(ValueError):
            collect.project(data, 2023, ['mock'], 0)

    def test_bad_empty_response(self):
        data = page(['mock'], 0)
        data['query']['conditions'] = []
        with self.assertRaises(ValueError):
            collect.project(data, 2023, ['mock'], 0)

    def test_duplicate_and_missing_page(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            ids = ['mock', 'unused']
            for year, batch, keys in collect.plan(ids):
                n, rows = collect.project(page(ids, 2 if year == 2023 else 0), year, keys, 0)
                d = dict(url=collect.query(year, keys, 0), dataset=collect.DATASETS[year], year=year,
                         offset=0, sha256='c'*64, total=n, rows=rows)
                f = folder/f'{year}-{batch}-0.json'
                f.write_text(json.dumps(d))
            result, receipts, total = compute(ids, folder)
            self.assertEqual(len(receipts), 7)
            self.assertEqual((total['rows'], total['cents'], total['matched']), (2, 8514, 1))
            self.assertEqual(result['unused']['rows'], 0)
            self.assertNotIn('Synthetic payer', str(public(total)))
            self.assertNotIn('mock', str(public(total)))
            path = folder/'2023-0-0.json'
            d = json.loads(path.read_text())
            d['rows'][1] = d['rows'][0]
            path.write_text(json.dumps(d))
            with self.assertRaisesRegex(ValueError, 'duplicate payment'):
                compute(ids, folder)
            path.unlink()
            with self.assertRaises(FileNotFoundError):
                compute(ids, folder)


class Snapshot(unittest.TestCase):
    def test_summary(self):
        d = json.loads(Path(__file__).with_name('summary.json').read_text())
        self.assertEqual(set(d), {'release', 'trials', 'matched', 'payerCount', 'rows', 'cents',
                                  'byRecipientType', 'byYear', 'queries'})
        self.assertEqual(d['trials'], 511)
        self.assertEqual(d['release'], collect.RELEASE)
        self.assertEqual(set(d['byYear']), {str(y) for y in collect.DATASETS})
        for key in ['byYear', 'byRecipientType']:
            groups = d[key].values()
            self.assertTrue(all(set(group) == {'rows', 'cents'} and all(
                type(v) is int and v >= 0 for v in group.values()) for group in groups))
            self.assertEqual(sum(x['rows'] for x in groups), d['rows'])
            self.assertEqual(sum(x['cents'] for x in groups), d['cents'])
        self.assertEqual((d['queries'], d['matched'], d['payerCount'], d['rows'], d['cents']),
                         (36, 9, 8, 1322, 846764453))


if __name__ == '__main__':
    unittest.main()
