from fractions import Fraction as F
from itertools import product
import gzip
import json
import unittest

from sensitivity import compare, DOCS


class Sensitivity(unittest.TestCase):
    def test_brute_force(self):
        # Enumerate every possible new flag count in both groups in two strata.
        for a, b, c, d in [(3,1,1,2), (1,2,3,2), (2,2,2,2)]:
            states = list(product(*(range(x+1) for x in (a,b,c,d))))
            def gap(s):
                return s[0]+s[1]-F(a*s[2],c)-F(b*s[3],d)
            scores = {s:gap(s) for s in states}
            for state, old in scores.items():
                i,j,k,l = state
                r = compare({"a":(a,i),"b":(b,j)}, {"a":(a+c,i+k),"b":(b+d,j+l)})
                self.assertEqual(old,r["residual"])
                best = min(sum(abs(x-y) for x,y in zip(state,t))
                           for t,new in scores.items() if old*new <= 0)
                self.assertEqual(best,sum(n for _,n in r["witness"]))

    def test_bad_support(self):
        for world in [(1,1),(2,0),(2,3)]:
            with self.assertRaises(ValueError):
                compare({"a":(1,1)}, {"a":world})

    def test_snapshot(self):
        data = json.loads((DOCS/"sensitivity.json").read_text())["groups"]
        source = json.loads(gzip.decompress((DOCS/"observatory-data.gz").read_bytes()))["global"]
        reversals = []
        for country in source["countries"]:
            code = country["country"]
            for axis in ["field","year"]:
                r = data[code][axis]
                def counts(x):
                    if axis == "year":
                        return dict(zip(map(str,source["years"]),x["years"]))
                    return {f["id"]:(f["total"],f["count"]) for f in x["fields"]}
                world = counts(source["world"])
                expected = F(0)
                for key,(n,k) in counts(country).items():
                    total, flags = world[key]
                    expected += F(n*(flags-k),total-n)
                net = country["count"]-expected
                self.assertEqual(net,F(r["residual"]))
                self.assertEqual(net+F(r["mix"]),F(r["raw"]))
                self.assertEqual(sum(F(row["gap"]) for row in r["rows"]),net)
                # Here every local cell is smaller than its complement.
                self.assertTrue(all(row["n"]<=row["m"] for row in r["rows"]))
                self.assertEqual(sum(n for _,n in r["witness"]),-(-abs(net)//1))
                if net*F(r["raw"])<0:
                    reversals.append((code,axis))
        self.assertEqual(len(data),220)
        self.assertEqual(reversals,[("NG","field")])


if __name__ == "__main__":
    unittest.main()
