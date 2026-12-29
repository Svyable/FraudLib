"""Network-free regression checks for the A4 projection and publication boundary."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import fetch as cms


def example():
    row = {'record_id': '1', 'program_year': '2021', 'payment_publication_date': cms.RELEASE,
           'total_amount_of_payment_usdollars': '2.50', 'covered_recipient_type': cms.TYPES[0],
           cms.TRIAL_FIELD: cms.NCT, cms.PAYER_FIELD + 'id': cms.PAYER_ID,
           cms.PAYER_FIELD + 'name': cms.PAYER, 'unpublished': 'test-only'}
    query = dict(conditions=[cms.condition(2021, False)], offset=0, limit=500,
                 count=True, results=True, properties=list(row))
    return dict(results=[row], count=1, query=query)


class Projection(unittest.TestCase):
    def test_projection(self):
        total, groups = cms.project(example(), 2021, False)
        self.assertEqual(total, dict(rows=1, cents=250))
        self.assertEqual(groups, {cms.TYPES[0]: total})

    def test_duplicate_or_truncated(self):
        d = example()
        d['count'] = 2
        with self.assertRaises(ValueError):
            cms.project(d, 2021, False)
        d['results'] *= 2
        with self.assertRaises(ValueError):
            cms.project(d, 2021, False)

    def test_bad_metadata(self):
        for key in [cms.TRIAL_FIELD, 'program_year', 'payment_publication_date',
                    'covered_recipient_type', cms.PAYER_FIELD + 'id', 'record_id']:
            d = example()
            d['results'][0][key] = 'different'
            with self.subTest(key=key), self.assertRaises(ValueError):
                cms.project(d, 2021, False)

    def test_unverified_empty_response(self):
        d = example()
        d.update(count=0, results=[])
        d['query']['conditions'] = []
        with self.assertRaises(ValueError):
            cms.project(d, 2021, False)
        with patch.object(cms, 'fetch', side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):
                cms.build()

    def test_bad_amounts(self):
        for amount in [0.1, '1.001', '-0.01', '1e2', 'NA']:
            with self.assertRaises(ValueError):
                cms.cents(amount)

    def test_control_must_be_institutional(self):
        d = example()
        d['query']['conditions'] = [cms.condition(2022, True)]
        d['results'][0].update(record_id=cms.CONTROL[2022][0], program_year='2022',
                               teaching_hospital_ccn='390111',
                               total_amount_of_payment_usdollars='11985.00',
                               clinicaltrials_gov_identifier='NCT04124614',
                               covered_recipient_type=cms.TYPES[1])
        d['results'][0][cms.PAYER_FIELD + 'id'] = '100000010725'
        with self.assertRaises(ValueError):
            cms.project(d, 2022, True)


class Snapshot(unittest.TestCase):
    def test_snapshot(self):
        d = json.loads(Path(__file__).with_name('public.json').read_text())
        self.assertEqual(set(d), {'nct', 'pmid', 'payer', 'payerId', 'count', 'cents',
                                  'publicationDate', 'byYear', 'byRecipientType', 'catalog',
                                  'receipts', 'control'})
        self.assertEqual((d['pmid'], d['nct'], d['payerId'], d['payer'], d['publicationDate']),
                         ('37458272', cms.NCT, cms.PAYER_ID, cms.PAYER, cms.RELEASE))
        self.assertEqual((d['count'], d['cents']), (962, 3433251383))
        for name, labels, values in [
                ('byYear', list(map(str, cms.DATASETS)),
                 [(188, 1149117139), (190, 750162364), (227, 850233148), (210, 355584700),
                  (147, 328154032), (0, 0), (0, 0)]),
                ('byRecipientType', cms.TYPES, [(239, 1268459861), (111, 5138301), (612, 2159653221)])]:
            self.assertEqual(d[name], {k: dict(rows=n, cents=c)
                                       for k, (n, c) in zip(labels, values, strict=True)})
            self.assertEqual(sum(z['rows'] for z in d[name].values()), d['count'])
            self.assertEqual(sum(z['cents'] for z in d[name].values()), d['cents'])
        control = dict(d['control'])
        refs = control.pop('receipts')
        self.assertEqual(control, dict(nct='NCT04124614', ccn='390111', count=2, cents=1316700))
        for control, receipts, years in [(False, d['receipts'], cms.DATASETS),
                                        (True, refs, cms.CONTROL)]:
            for r, year in zip(receipts, years, strict=True):
                self.assertEqual(set(r), {'url', 'dataset', 'year', 'sha256', 'retrieved'})
                self.assertEqual((r['year'], r['dataset'], r['url']),
                                 (year, cms.DATASETS[year], cms.url_for(year, control)))
        self.assertEqual(set(d['catalog']), {'url', 'sha256', 'retrieved'})
        self.assertEqual(d['catalog']['url'], cms.CATALOG)
        for r in [d['catalog'], *refs, *d['receipts']]:
            self.assertRegex(r['sha256'], r'^[0-9a-f]{64}$')
            self.assertRegex(r['retrieved'], r'^2026-12-29T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$')


if __name__ == '__main__':
    unittest.main()
