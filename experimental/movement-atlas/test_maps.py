"""Small independent checks on the geometry and nearest-neighbor definitions."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build
import diagnose


class Maps(unittest.TestCase):
    def test_rigid_alignment_can_reflect_without_changing_lengths(self):
        ref = [-3-2j, 1+2j, 2+0j]
        x = [v.conjugate() * 1j for v in ref]
        self.assertLess(max(abs(v-w) for v,w in zip(build.align(x, ref), ref)), 1e-10)
        larger = build.align([2*v for v in x], ref)
        self.assertAlmostEqual(abs(larger[0]-larger[1]), 2*abs(ref[0]-ref[1]))

    def test_recover_triangle_and_detect_stress(self):
        lengths = [3, 4, 5]
        triangle = build.embed(3, lengths)
        self.assertLess(build.stress(triangle, lengths), 1e-6)
        self.assertAlmostEqual(build.stress([0j]*3, lengths), 1)
        self.assertAlmostEqual(build.stress([0j, 3j, 4+0j], lengths), 0)

    def test_bad_pair_counts_and_nonfinite_data_fail(self):
        for distances in ([1, 2], [1, 2, math.nan], [1, 2, -3]):
            with self.assertRaises(ValueError):
                build.embed(3, distances)

    def test_roundoff_applies_only_to_the_fit(self):
        build.compare({'xy': [[1.000003, 0.]]}, {'xy': [[1., 0.]]})
        for column, difference in [('d', 1e-10), ('stress', 1e-5), ('xy', 1e-3)]:
            with self.subTest(column=column), self.assertRaises(ValueError):
                build.compare({column: [1.+difference]}, {column: [1.]})

    def test_tied_nearest_neighbors_get_fractional_credit(self):
        self.assertEqual(diagnose.shared([[1, 2], [0], [1]], [[2], [0], [0]]), 1.5)
        self.assertEqual(diagnose.shared([[1, 2]], [[1, 2]]), .5)


if __name__ == '__main__':
    unittest.main()
