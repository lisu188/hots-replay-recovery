import unittest
from collections import Counter, defaultdict
from itertools import combinations, permutations, product

from active_order_98348 import MASK, advance, initialize, pass_order, reuse_batch, run_pass
from active_interleavings_98858 import interleavings
from verify_active_order_98858 import check_stream, literal_init, literal_step


class ActiveOrder(unittest.TestCase):
    def test_move_and_retire(self):
        for size in range(9):
            original = tuple(range(size))
            for flags in product((False, True), repeat=size):
                expected = list(original)
                for slot, flag in enumerate(flags):
                    if flag:
                        expected.remove(slot)
                        expected.insert(0, slot)
                self.assertEqual(pass_order(original, flags), tuple(expected))
                self.assertEqual(reuse_batch(original, flags), tuple((s, 2) for s in expected))
        self.assertEqual(pass_order([1022, 0, 5], [True, False, True]), (5, 1022, 0))

    def test_interleavings_all_partial_observations(self):
        # Exhaustive oracle, counting orders once per choice of the moved visible prefix.
        all_slots = tuple(range(5))
        first, second = all_slots[:3], all_slots[3:]
        truth = defaultdict(Counter)
        for placement in combinations(all_slots, 3):
            a, b = iter(first), iter(second)
            original = tuple(next(a) if k in placement else next(b) for k in all_slots)
            for pattern in product((-1, 0, 1), repeat=5):  # hidden, kept, moved
                left, right = [], []
                for unit, decision in zip(original, pattern):
                    if decision == 1:
                        left.insert(0, unit)
                    if decision == 0:
                        right.append(unit)
                truth[tuple(left + right)][len(left)] += 1
        for size in range(len(all_slots) + 1):
            for obs in permutations(all_slots, size):
                self.assertEqual(interleavings(first, second, obs), truth.get(obs, {}), obs)

    def test_single_kind_and_interleaving(self):
        self.assertEqual(interleavings([0, 1, 2], [], [2, 0, 1]), {1: 1, 2: 1})
        self.assertEqual(interleavings([], [], []), {0: 1})
        # At cut 2 each chain separately fits, but chaining both families creates a cycle.
        self.assertNotIn(2, interleavings([0, 1], [2, 3], [0, 3, 1, 2]))

    def test_decision_values(self):
        raw = bytes(range(248))
        table = tuple(int.from_bytes(raw[i:i + 4], "little") for i in range(0, 244, 4))
        self.assertEqual(check_stream(raw), 16512)
        for value in (0, 1, 0x7fffffff, 0x80000000, 0xdeadbeef, MASK):
            initial = initialize(value)
            self.assertEqual(initial, literal_init(value))
            self.assertEqual(advance(initial, table), literal_step(initial, raw))
        self.assertEqual(initialize(0xdeadbeef), (0xdeadbeef, 0x80140874))
        self.assertEqual(advance((0, 0), table)[1], 0xb8c8d4d8)
        self.assertEqual(run_pass((), (0, 0), table), ((), (0, 0)))

    def test_reject_bad_inputs(self):
        for bad in ([1, 1], [1023], [-1], [True]):
            with self.assertRaises(ValueError):
                pass_order(bad, [False] * len(bad))
        for bad in ([], [False, True], [1]):
            with self.assertRaises(ValueError):
                pass_order([0], bad)
        for bad in (-1, 2**32, True, 1.0):
            with self.assertRaises(ValueError):
                initialize(bad)
        for bad in (1, 244, 0xbc000000, 0xd40000, 0xec00):
            with self.assertRaises(ValueError):
                advance((0, bad), [0] * 61)
        for a, b, obs in (([0], [1], [2]), ([0], [1], [1, 1]), ([1], [1], [])):
            with self.assertRaises(ValueError):
                interleavings(a, b, obs)


if __name__ == "__main__":
    unittest.main()
