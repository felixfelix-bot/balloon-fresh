"""Sequential three-hop candidate-policy model using simulated test credits only.

Each transition is an indivisible MODEL step. Snapshot/replay is not persistence
or distributed atomicity. A grant models one successful crossing, not proof of it.
"""
import copy
import json

from ledger import _nonnegative_integer
from quotes import quote_chain


class Chain:
    """P -> A -> B -> C; explicit costs per crossing, no default tariff/policy.

    Prefunded grants lock the payer's cash in per-edge escrow until settlement.
    Bounded-credit grants create a payer liability and provider receivable.
    Limits apply to aggregate unsettled receivables per directed neighbor.
    """

    def __init__(self, policy, *, costs, balances, limits):
        costs, balances, limits = list(costs), list(balances), list(limits)
        if policy not in ('prefunded', 'bounded-credit'):
            raise ValueError('explicit candidate policy required')
        if (len(costs), len(balances), len(limits)) != (3, 4, 3):
            raise ValueError('exactly three hops and four parties required')
        for value in [*balances, *limits]:
            _nonnegative_integer(value, 'balance/limit')
        self.amounts = [row[0] for row in quote_chain(costs)]
        self.policy, self.balances, self.limits = policy, balances, limits
        self.records = {}

    def _hop(self, hop):
        if type(hop) is not int or not 0 <= hop < 3:
            raise ValueError('invalid hop')

    def grant(self, hop, crossing, size):
        self._hop(hop)
        _nonnegative_integer(size, 'size')
        if type(crossing) is not str or not crossing:
            raise ValueError('nonempty crossing ID required')
        key = (hop, crossing)
        if key in self.records:
            if self.records[key][0] != size:
                raise ValueError('crossing ID conflict')
            return
        if hop and (hop - 1, crossing) not in self.records:
            raise ValueError('upstream crossing required')
        if hop and self.records[hop - 1, crossing][0] != size:
            raise ValueError('crossing size conflict')
        amount = self.amounts[hop]
        if self.policy == 'prefunded':
            if self.balances[hop] < amount:
                raise ValueError('insufficient prefunding')
            self.balances[hop] -= amount
        elif self.report()['outstanding'][hop] + amount > self.limits[hop]:
            raise ValueError('neighbor credit limit exceeded')
        self.records[key] = (size, False)

    def settle(self, hop, crossing):
        self._hop(hop)
        key = (hop, crossing)
        if key not in self.records:
            raise ValueError('grant required')
        size, settled = self.records[key]
        if settled:
            return
        amount = self.amounts[hop]
        if self.policy == 'bounded-credit':
            if self.balances[hop] < amount:
                raise ValueError('payer cannot settle')
            self.balances[hop] -= amount
        self.balances[hop + 1] += amount
        self.records[key] = (size, True)

    def report(self):
        outstanding = [0, 0, 0]
        crossed = [0, 0, 0]
        for (hop, _), (size, settled) in self.records.items():
            crossed[hop] += size
            if not settled:
                outstanding[hop] += self.amounts[hop]
        escrow = outstanding if self.policy == 'prefunded' else [0, 0, 0]
        debt = outstanding if self.policy == 'bounded-credit' else [0, 0, 0]
        parties = []
        for i, name in enumerate(('P', 'A', 'B', 'C')):
            receivable = debt[i - 1] if i else 0
            payable = debt[i] if i < 3 else 0
            locked = escrow[i] if i < 3 else 0
            parties.append(dict(name=name, cash=self.balances[i], escrow=locked,
                                receivable=receivable, payable=payable,
                                exposure=receivable,
                                net=self.balances[i] + locked + receivable - payable))
        return dict(parties=parties, balances=self.balances.copy(),
                    outstanding=outstanding, crossed_bytes=crossed,
                    delivered_bytes=crossed[2], escrow=sum(escrow),
                    conservation=sum(p['net'] for p in parties))


def compare(*, costs, balances, limits, size):
    """48 deterministic stops/restarts around every grant/settle, both policies.

    A simulated crash preserves the last completed whole model step via deepcopy;
    recovery replays ALL operations (including ambiguous already-completed ones).
    It does not kill a process or inject failures inside a transition.
    """
    results = []
    operations = [(action, hop) for hop in range(3) for action in ('grant', 'settle')]

    def apply(chain, operation):
        action, hop = operation
        if action == 'grant':
            chain.grant(hop, 'crossing-1', size)
        else:
            chain.settle(hop, 'crossing-1')

    for policy in ('prefunded', 'bounded-credit'):
        for mode in ('stop', 'crash'):
            for index, (action, hop) in enumerate(operations):
                for side in ('before', 'after'):
                    chain = Chain(policy, costs=costs, balances=balances, limits=limits)
                    for operation in operations[:index + (side == 'after')]:
                        apply(chain, operation)
                    row = dict(policy=policy, mode=mode, action=action, hop=hop,
                               side=side, stopped=chain.report())
                    if mode == 'crash':
                        chain = copy.deepcopy(chain)
                        for operation in operations:
                            apply(chain, operation)
                        row['recovered'] = chain.report()
                    results.append(row)
    return results


if __name__ == '__main__':
    # Illustrative fixture, not default policy or price recommendations.
    print(json.dumps(compare(costs=(2, 3, 1), balances=(20, 20, 20, 20),
                             limits=(6, 4, 1), size=7), indent=2))
