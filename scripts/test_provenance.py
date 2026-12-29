import tempfile
import unittest
from pathlib import Path

import numpy as np

from archive_check import inspect
from figure_check import audit, compare


class TestEvidence(unittest.TestCase):
    def test_similarity(self):
        x = np.arange(9)
        self.assertTrue(compare(x, x)["identical"])
        self.assertFalse(compare(x, x+1)["identical"])
        self.assertEqual(compare(x, x+1)["r"], 1)
        with self.assertRaises(ValueError):
            compare(x, x*0)

    def test_capture(self):
        stamp = "20250101000000"
        rows = [["timestamp", "original", "mimetype", "statuscode", "digest"],
                [stamp, "https://example.org/a", "image/jpeg", "200",
                 "VGMT4NSHA2AWVOR6EVYXQUGCNSONBWE5"]]
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / stamp
            def state():
                return next(inspect(rows, p.parent))["state"]
            self.assertEqual(state(), "index only")
            p.write_bytes(b"abc")
            self.assertEqual(state(), "match")
            p.write_bytes(b"abcd")
            self.assertEqual(state(), "mismatch")
            with self.assertRaises(ValueError):
                audit(p, {"sha256": "wrong"})
            rows[1][3] = "301"
            self.assertEqual(state(), "non-200")


if __name__ == "__main__":
    unittest.main()
