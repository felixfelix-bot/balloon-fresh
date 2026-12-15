import unittest
import reconcile as r


class ReconciliationTests(unittest.TestCase):
    def test_strict_parser(self):
        self.assertEqual(r.parse('(a (b "with (paren)"))'), ['a', ['b', 'with (paren)']])
        for bad in ('(a', '(a))', '(a)(b)'):
            with self.assertRaises(ValueError):
                r.parse(bad)

    def test_mechanics_are_not_deleted(self):
        for ref in r.MECHANICAL:
            self.assertEqual(r.action(ref, {}, None)[0], 'keep')
        self.assertEqual(r.action('UNKNOWN', {}, None)[0], 'unmatched')

    def test_no_radio_alias_by_count(self):
        self.assertEqual(r.action('U_E28', {}, None)[0], 'remove')
        self.assertEqual(r.action('U_LORA1280', None, {})[0], 'add')

    def test_same_ref_different_function_is_change(self):
        c = dict(value='part', footprint='lib:part', endpoints={'1': 'GND'})
        s = dict(value='part', footprint='lib:part', endpoints={'1': {'net': 'GND'}})
        self.assertEqual(r.action('U_CUT1', c, s)[0], 'keep')
        s = dict(value='part', footprint='lib:part', endpoints={'1': {'net': '+3V3'}})
        self.assertEqual(r.action('U_CUT1', c, s)[0], 'change')

    def test_source_pinned_population(self):
        rows = r.source_rows(r.git_bytes(r.NET).decode())
        self.assertEqual(len(rows), 99)
        self.assertTrue({'U2','U3','C_CAP1','C_CAP2','U5','U_CUT1'} <= rows.keys())
        self.assertTrue({'U_C','U_E28','U_LORA1280'}.isdisjoint(rows))
        self.assertEqual(set(rows['R_SH1']['endpoints']), {'1','2','3','4'})
        self.assertEqual(rows['U_CUT1']['endpoints']['1']['function'], 'LE')

    def test_storage_and_support_never_removed(self):
        for ref in ('C_CAP1', 'C_CAP2', 'U5', 'U7', 'J_PROG'):
            self.assertEqual(r.action(ref, None, {})[0], 'add')


if __name__ == '__main__':
    unittest.main()
