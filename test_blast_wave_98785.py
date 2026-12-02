import copy
from itertools import combinations
from math import factorial
import unittest

from blast_wave_98785 import minimum_batches, replay_plan
from unit_slot_pool import UnitSlotPool


def all_pool_histories(n):
    """Try every nonempty descending release subset and every possible next pop."""
    initial = UnitSlotPool()
    for i in range(n):
        assert initial.allocate() == (i,1)
    best = {}

    def search(pool, held, ready_count, allocations, drain_count):
        if len(allocations)==n:
            best[allocations] = min(drain_count,best.get(allocations, n+1))
            return
        if ready_count:
            after=copy.deepcopy(pool)
            slot,generation = after.allocate()
            assert generation==2
            search(after,held,ready_count-1,allocations+(slot,),drain_count)
        for size in range(1,len(held)+1):
            for subset in combinations(sorted(held,reverse=True),size):
                after=copy.deepcopy(pool)
                for slot in subset:
                    after.retire((slot,1))
                after.drain()
                search(after,held-set(subset),ready_count+size,allocations,drain_count+1)

    search(initial,set(range(n)),0,(),0)
    return best


class ReverseRetirementBatches(unittest.TestCase):
    def test_exact_cost_for_all_small_pool_histories(self):
        for n in range(1,6):
            minimum=all_pool_histories(n)
            self.assertEqual(len(minimum),factorial(n))
            for slots, cost in minimum.items():
                plan=minimum_batches(slots)
                self.assertEqual(len(plan),cost,slots)
                replay_plan(slots,plan)

    def test_single_slot_generation_rule(self):
        with self.assertRaises(ValueError):
            minimum_batches([0,2,0])
        self.assertEqual(minimum_batches([]),())


if __name__=="__main__":
    unittest.main()
