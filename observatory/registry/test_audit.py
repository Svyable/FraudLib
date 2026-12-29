"""Synthetic boundary and regression checks. Run from any directory."""
import json
import unittest
from fractions import Fraction

import audit


def sample():
    ids = ['g2', 'total', 'g1']
    counts = [{'groupId': i, 'value': s} for i, s in zip(ids, ['30', '40', '10'])]
    means = [{'groupId': i, 'value': s} for i, s in zip(reversed(ids), ['20', '35', '40'])]
    return dict(groups=[dict(id=i, title='Total' if i == 'total' else i,
                             description=audit.TOTAL if i == 'total' else '') for i in ids],
                denoms=[dict(units='Participants', counts=counts)],
                measures=[dict(title='Age, Continuous', paramType='MEAN', unitOfMeasure='Years',
                               classes=[dict(categories=[dict(measurements=means)])])])


class AuditTests(unittest.TestCase):
    def test_group_join_and_weighting(self):
        table = sample()
        (d, r), detail = audit.check(table)
        self.assertEqual((d, r), (0, 1))
        self.assertEqual(detail['means'], ['40', '20', '35'])

    def test_closed_boundary(self):
        # Largest plausible pooled mean equals the lowest plausible total.
        diff, radius = audit.residual([10, 30, 40], list(map(audit.number, ['20', '40', '36'])))
        self.assertEqual((diff, radius), (1, 1))
        self.assertEqual(audit.summarise({(diff, radius): 2})['incompatible'], 0)

    def test_trailing_zero_and_nesting(self):
        diff, radius = audit.residual([10, 30, 40], list(map(audit.number, ['20', '40', '36.0'])))
        self.assertEqual((diff, radius), (1, Fraction(11, 20)))
        self.assertEqual(audit.summarise({(diff, radius): 3, (2, 1): 5}),
                         dict(eligible=8, incompatible=8, coarse=5))

    def test_missing_duplicate_and_nonadditive(self):
        for s in ('NA', '0', '1e2', '-3', 'unknown'):
            self.assertIsNone(audit.number(s))
        table = sample()
        table['denoms'][0]['counts'][0]['value'] = '31'
        self.assertEqual(audit.check(table), 'nonadditive_counts')
        table['denoms'][0]['counts'][0]['groupId'] = 'g1'
        self.assertEqual(audit.check(table), 'participant_denominator')

    def test_unsupported_populations(self):
        table = sample()
        table['measures'][0]['denoms'] = table['denoms']
        self.assertEqual(audit.check(table), 'alternate_population_or_description')
        table = sample()
        table['measures'][0]['classes'][0]['title'] = 'Subset'
        self.assertEqual(audit.check(table), 'subgroups')

    def test_projection(self):
        metadata = json.loads((audit.HERE / 'queries.json').read_text())
        margins = (audit.HERE / 'margins.tsv').read_text()
        expected = json.loads((audit.HERE / 'summary.json').read_text())
        self.assertEqual(audit.verify(metadata, margins), expected)
        with self.assertRaises(ValueError):
            audit.verify(metadata, margins + margins.splitlines()[1]+'\n')
        with self.assertRaises(ValueError):
            audit.verify(metadata, margins.rsplit('\n', 2)[0])


if __name__ == '__main__':
    unittest.main()
