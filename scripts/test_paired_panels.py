import unittest

import numpy as np

from paired_panels import crop, grid, mice, score


class PanelTests(unittest.TestCase):
    def test_grid_with_shared_horizontal_bands(self):
        rng = np.random.default_rng(42)
        bands = np.arange(12)[:, None] * 200
        a = bands + rng.normal(size=(12, 8))
        spec = dict(size=[4, 3], x=[0, 4], y=[0, 3, 6, 9], dy=12, labels=["a", "b"])
        rows = list(grid(np.vstack([a, a]), spec))
        self.assertEqual(len(rows), 64)
        self.assertEqual(sum(r[-1] for r in rows), 8)
        self.assertGreater(rows[1][2], .99)
        self.assertLess(rows[1][3], .9)
        swapped = list(grid(np.vstack([a, np.roll(a, 4, axis=1)]), spec))
        self.assertEqual(swapped[0][-1], 0)
        self.assertEqual(swapped[1][-1], 1)

    def test_two_time_points(self):
        spec = dict(size=[4, 4], groups={"a": [0], "b": [4]}, weeks={"start": 0, "end": 4},
                    offset={"a": 0, "b": 0})
        x = np.arange(16).reshape(4, 4)
        rows = list(mice(np.block([[x, x], [x, -x]]), spec))
        self.assertEqual([r[2] for r in rows], [1, -1])
        with self.assertRaises(ValueError):
            score(x, x*0)
        with self.assertRaises(ValueError):
            crop(x, -1, 0, 4, 4)


if __name__ == "__main__":
    unittest.main()
