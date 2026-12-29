"""Synthetic cases. No study identifiers or participant data."""
import json
import unittest
from fractions import Fraction

import audit
import variance
from test_audit import sample


class VarianceTests(unittest.TestCase):
    def test_integer_certificate(self):
        # Arm bounds are 4*(2.5)^2, 4*(1.5)^2. Total ceiling is 10*(1.5)^2.
        values = list(map(audit.number, ['3', '2', '1']))
        self.assertEqual(variance.bounds([5, 5, 10], values), (50, 68, 45))

    def test_labels_rounding_and_total_order(self):
        b = sample()
        m = b['measures'][0]
        m['dispersionType'] = 'STANDARD_DEVIATION'
        rows = m['classes'][0]['categories'][0]['measurements']
        for row in rows:
            row['spread'] = {'g1':'2.0', 'g2':'3.0', 'total':'1.0'}[row['groupId']]
        a, total, ceiling, mean = variance.screen(b, audit.check(b))
        self.assertEqual(Fraction(a, ceiling), Fraction(29*59**2, 40*21**2))
        self.assertEqual(Fraction(total-a, ceiling), Fraction(9*39**2, 40*21**2))
        self.assertEqual(mean, 0)

    def test_declared_sd_only(self):
        b = sample()
        m = b['measures'][0]
        self.assertIsNone(variance.screen(b, audit.check(b)))
        m['dispersionType'] = 'STANDARD_DEVIATION'
        for row in m['classes'][0]['categories'][0]['measurements']:
            row['spread'] = '0'
        self.assertIsNone(variance.screen(b, audit.check(b)))

    def test_strict_boundary_and_union(self):
        pilot = dict(source='synthetic', dataTimestamp='sample', eligible=8, incompatible=3)
        data = variance.HEADER + '1\t2\t2\t0\t1\n2\t3\t2\t1\t2\n3\t4\t2\t0\t4\n'
        summary = variance.verify(data, pilot)
        self.assertEqual(summary['single_arm'], 4)
        self.assertEqual(summary['summed_arms'], 6)
        self.assertEqual(summary['unique_review'], 7)
        with self.assertRaises(ValueError):
            variance.verify(data, dict(pilot, incompatible=4))
        with self.assertRaises(ValueError):
            variance.verify(data + '1\t2\t2\t0\t1\n', pilot)

    def test_release(self):
        root = variance.ROOT
        source = json.loads((root / 'summary.json').read_text())
        table = (root / 'variance.tsv').read_text()
        result = variance.verify(table, source)
        self.assertEqual(result, json.loads((root / 'variance.json').read_text()))


if __name__ == '__main__':
    unittest.main()
