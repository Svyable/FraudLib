import unittest
import screen
from fractions import Fraction as F

class TestDispersion(unittest.TestCase):
    def row(self,t='5.0'):
        return dict(counts=[4,4,8],means=['40','40','40'],spreads=['5.0','5.0',t])

    def test_intersection(self):
        a,b,c,d=screen.measure(self.row())
        self.assertLessEqual(max(a,c),min(b,d))

    def test_spread(self):
        a,b,c,d=screen.measure(self.row('50'))
        self.assertLess(b,c)
        r=self.row()
        r['means']=['30','50','40']
        a,b,c,d=screen.measure(r)
        self.assertGreater(a,d)

    def test_printed_precision(self):
        self.assertEqual(screen.bounds('1.00',False),(F(199,200),F(201,200)))
        self.assertEqual(screen.bounds('1.00',True),(F(1,2),F(3,2)))

    def test_sensitivity(self):
        r=self.row('0.12')
        r['spreads']=['0.12']*3
        a,b,c,d=screen.measure(r,True)
        self.assertEqual((a,c),(0,0))

    def test_units(self):
        for t in ['','0','-1','SE','1e2']:
            with self.assertRaises(ValueError):
                screen.measure(self.row(t))

    def test_bad_count(self):
        r=self.row()
        r['counts'][-1]=9
        with self.assertRaises(ValueError):
            screen.measure(r)

if __name__=='__main__':
    unittest.main()
