"""Boundary-state model tests, not process/storage crash tests."""
import copy
import unittest

from credit_exposure import Chain, compare


class ExposureTests(unittest.TestCase):
    def chain(self, policy='bounded-credit', limits=(6, 4, 1)):
        return Chain(policy, costs=(2, 3, 1), balances=(20, 20, 20, 20), limits=limits)

    def test_all_stop_and_crash_boundaries(self):
        rows = compare(costs=(2, 3, 1), balances=(20, 20, 20, 20),
                       limits=(6, 4, 1), size=7)
        self.assertEqual(len(rows), 48)  # 2 policies * 2 modes * 6 ops * 2 sides
        for row in rows:
            with self.subTest(row=row):
                state = row['stopped']
                self.assertEqual(state['conservation'], 80)
                self.assertEqual(sum(p['receivable'] for p in state['parties']),
                                 sum(p['payable'] for p in state['parties']))
                for party, bound in zip(state['parties'][1:], (6, 4, 1)):
                    self.assertLessEqual(party['exposure'], bound)
                    if row['policy'] == 'prefunded':
                        self.assertEqual(party['exposure'], 0)
                if row['mode'] == 'crash':
                    self.assertEqual(row['recovered']['delivered_bytes'], 7)
                    self.assertEqual(row['recovered']['balances'], [14, 22, 23, 21])
                    self.assertEqual(row['recovered']['conservation'], 80)
                    self.assertEqual(row['recovered']['outstanding'], [0, 0, 0])

    def test_limit_cumulative_and_retry(self):
        c = self.chain()
        for hop in range(3):
            c.grant(hop, 'crossing-1', 7)
            before = c.report()
            c.grant(hop, 'crossing-1', 7)
            self.assertEqual(c.report(), before)
            with self.assertRaises(ValueError):
                c.grant(hop, 'crossing-2', 7)
            self.assertEqual(c.report(), before)
            c.settle(hop, 'crossing-1')
            before = c.report()
            c.settle(hop, 'crossing-1')
            self.assertEqual(c.report(), before)
        # A real retransmission is a NEW crossing, not an RPC replay.
        for hop in range(3):
            c.grant(hop, 'crossing-2', 7)
            c.settle(hop, 'crossing-2')
        self.assertEqual(c.report()['balances'], [8, 24, 26, 22])
        self.assertEqual(c.report()['delivered_bytes'], 14)

    def test_multiple_outstanding_per_neighbor(self):
        for target in range(3):
            c = self.chain(limits=tuple(2 * a if i == target else 10 * a
                                       for i, a in enumerate((6, 4, 1))))
            for crossing in ('one', 'two'):
                for hop in range(3):
                    c.grant(hop, crossing, 7)
            for hop in range(target):
                c.grant(hop, 'three', 7)
            before = c.report()
            with self.assertRaisesRegex(ValueError, 'neighbor credit limit'):
                c.grant(target, 'three', 7)
            self.assertEqual(c.report(), before)
            self.assertEqual(before['outstanding'][target], 2 * c.amounts[target])
            c.settle(target, 'one')
            c.grant(target, 'three', 7)
            self.assertEqual(c.report()['conservation'], 80)

    def test_prefund_and_insolvent_settlement(self):
        for policy in ('prefunded', 'bounded-credit'):
            c = Chain(policy, costs=(2, 3, 1), balances=(0, 0, 0, 0), limits=(6, 4, 1))
            if policy == 'prefunded':
                with self.assertRaises(ValueError):
                    c.grant(0, 'x', 7)
            else:
                c.grant(0, 'x', 7)
                before = c.report()
                with self.assertRaises(ValueError):
                    c.settle(0, 'x')
                self.assertEqual(c.report(), before)
                self.assertEqual(before['parties'][1]['exposure'], 6)

    def test_conflicts_order_and_validation(self):
        c = self.chain()
        for hop in (-1, 3, True):
            with self.assertRaises(ValueError):
                c.grant(hop, 'x', 7)
        for size in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                c.grant(0, 'x', size)
        with self.assertRaises(ValueError):
            c.grant(0, '', 7)
        with self.assertRaises(ValueError):
            c.grant(1, 'x', 7)
        with self.assertRaises(ValueError):
            c.settle(0, 'x')
        c.grant(0, 'x', 7)
        for hop in (0, 1):
            with self.assertRaises(ValueError):
                c.grant(hop, 'x', 8)
        for policy, costs, balances, limits in [
            ('auto', (1, 1, 1), (0, 0, 0, 0), (1, 1, 1)),
            ('prefunded', (1,), (0, 0, 0, 0), (1, 1, 1)),
            ('prefunded', (1, 1, 1), (0,), (1, 1, 1)),
            ('prefunded', (1, 1, 1), (0, 0, 0, 0), (True, 1, 1)),
        ]:
            with self.assertRaises(ValueError):
                Chain(policy, costs=costs, balances=balances, limits=limits)

    def test_snapshot_is_independent_and_zero_cost(self):
        c = Chain('prefunded', costs=(0, 0, 0), balances=(0, 0, 0, 0), limits=(0, 0, 0))
        for hop in range(3):
            c.grant(hop, 'x', 0)
        recovered = copy.deepcopy(c)
        recovered.settle(0, 'x')
        self.assertNotEqual(c.records, recovered.records)
        self.assertEqual(c.report()['conservation'], 0)
