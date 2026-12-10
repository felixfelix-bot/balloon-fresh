"""Executable budget contracts; no hardware qualification is implied."""
import copy
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('budget', ROOT / 'scripts/base_station_power_budget.py')
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.data = b.load()

    def test_published_conditional_subtotal(self):
        r = b.calculate(self.data, ('f33', 'f33'), ('rx', 'tx'))
        self.assertAlmostEqual(r['five_v_known_a'], 1.263)
        self.assertAlmostEqual(r['ldo_known_loss_w']['mcu'], .6035)
        self.assertFalse(r['regulator_approved'])
        self.assertIsNone(r['five_v_total_a'])

    def test_small_and_mixed(self):
        for pops, expected in [(('small', 'small'), .396), (('small', 'f33'), 1.261), (('f33', 'small'), .398)]:
            self.assertAlmostEqual(b.calculate(self.data, pops, ('rx', 'tx'))['five_v_known_a'], expected)

    def test_rails_not_amps_added(self):
        r = b.calculate(self.data, ('f33', 'small'), ('rx', 'tx'))
        self.assertAlmostEqual(r['rail_known_a']['5V'], .008)
        self.assertAlmostEqual(r['rail_known_a']['3V3_RADIO'], .035)
        self.assertAlmostEqual(r['five_v_known_w'], 5 * .398)
        self.assertAlmostEqual(r['load_known_w'] + sum(r['ldo_known_loss_w'].values()), r['five_v_known_w'])

    def test_concurrent_modes(self):
        self.assertAlmostEqual(b.calculate(self.data, ('f33', 'f33'), ('tx', 'tx'))['five_v_known_a'], 2.455)
        self.assertGreater(b.calculate(self.data, ('small', 'small'), ('tx', 'rx'))['five_v_known_a'], .355)

    def test_startup_unknown_not_zero(self):
        all_modes = b.scenarios(self.data)
        self.assertEqual(len(all_modes), 108)
        self.assertEqual({r['mcu_mode'] for r in all_modes}, {'wifi_tx', 'wifi_rx', 'startup'})
        r = b.calculate(self.data, ('small', 'f33'), ('startup', 'startup'), 'startup')
        self.assertIsNone(r['five_v_total_a'])
        self.assertIn('ch1:startup', r['unknowns'])

    def test_excluded_unknown_rejected(self):
        del self.data['unresolved']['ethernet']
        with self.assertRaises(ValueError):
            b.calculate(self.data)

    def test_unknown_zero_rejected(self):
        self.data['unresolved']['sx1280']['current_a'] = 0
        with self.assertRaises(ValueError):
            b.calculate(self.data)

    def test_wrong_supply_rejected(self):
        self.data['modules']['f33']['rail'] = '3V3_RADIO'
        with self.assertRaises(ValueError):
            b.calculate(self.data)

    def test_duplicate_population_rejected(self):
        with self.assertRaises(ValueError):
            b.calculate(self.data, ('small+f33', 'f33'))
        with self.assertRaises(ValueError):
            b.calculate(self.data, ('small', 'f33', 'small'))

    def test_operating_not_max(self):
        r = b.calculate(self.data)
        self.assertTrue(r['unbounded_operating_data'])
        self.assertIsNone(r['guaranteed_max_w'])

    def test_bad_number(self):
        for value in [-1, float('nan'), float('inf'), True]:
            d = copy.deepcopy(self.data)
            d['modules']['f33']['modes']['433_tx']['operating_a'] = value
            with self.assertRaises(ValueError):
                b.calculate(d)

    def test_source_separate(self):
        r = b.calculate(self.data)
        self.assertIsNone(r['source_total_a'])
        self.assertIsNone(b.source_current(r, 9, None)['electronics_known_a'])
        s = b.source_current(r, 9, .85)
        self.assertAlmostEqual(s['electronics_known_a'], r['five_v_known_w'] / 9 / .85)
        self.assertIsNone(s['source_total_a'])
        with self.assertRaises(ValueError):
            b.source_current(r, 8, .85)

    def test_modes_fail_closed(self):
        with self.assertRaises(ValueError):
            b.calculate(self.data, modes=('off', 'tx'))
        with self.assertRaises(ValueError):
            b.calculate(self.data, mcu_mode='made_up')


if __name__ == '__main__':
    unittest.main()
