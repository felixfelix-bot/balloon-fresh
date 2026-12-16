"""Arithmetic tests, NOT device/thermal qualification. Run unittest discovery here."""
import importlib.util
from pathlib import Path
import unittest


class TimingModelTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).with_name('cut_timing_model.py')
        self.assertTrue(path.exists(), 'timing model deliverable missing')
        spec = importlib.util.spec_from_file_location('cut_timing_model', path)
        assert spec is not None and spec.loader is not None
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)

    def test_nominal_units(self):
        self.assertAlmostEqual(self.m.width_s(100_000, 2.2e-6), .220)

    def test_conditional_corners(self):
        lo, hi = self.m.passive_interval_s()
        self.assertAlmostEqual(lo, .16495083)
        self.assertAlmostEqual(hi, .28389383)
        self.assertLess(lo, self.m.planning_target_s())

    def test_bias_sensitivity(self):
        lo, hi = self.m.passive_interval_s(bias_min=.8)
        self.assertAlmostEqual(lo, .16495083 * .8)
        self.assertAlmostEqual(hi, .28389383)

    def test_invalid_factors(self):
        for bias in (-.1, 1.1, float('nan')):
            with self.assertRaises(ValueError):
                self.m.passive_interval_s(bias_min=bias)
        with self.assertRaises(ValueError):
            self.m.width_s(-1, 1)

    def test_target_rederived(self):
        self.assertAlmostEqual(self.m.planning_target_s(), .21992741714235143)

    def test_no_guarantee_manufactured(self):
        self.assertIsNone(self.m.GUARANTEED_MIN_S)
        self.assertIsNone(self.m.GUARANTEED_MAX_S)


if __name__ == '__main__':
    unittest.main()
