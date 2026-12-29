import unittest
from itertools import permutations, product

from active_order_98348 import pass_order
from blocker_death_wire import BLOCKERS
from unit_group_visit_98858 import demonstrate, from_end, invert_pass, removal_order


class UnitGroupVisit(unittest.TestCase):
    def setUp(self):
        a, b = BLOCKERS
        self.layout = {5: (a, 2, 1), 2: (b, 9, 0), 9: (a, 1, 1), 0: (a, 0, 3), 7: (b, 7, 0)}
        self.chronology = (9, 5, 0, 7, 2)

    def test_from_end(self):
        group = [8, 2, 3, 5]
        self.assertEqual([from_end(group, n) for n in range(5, -2, -1)], [None, 8, 2, 3, 5, None, None])
        self.assertIsNone(from_end([], 1))

    def test_sort_removes_list_information(self):
        distinct = set()
        for order in permutations(self.layout):
            reference = removal_order(order, self.layout, False)
            self.assertEqual(reference, tuple(sorted(order, key=lambda i: BLOCKERS.index(self.layout[i][0]))))
            self.assertEqual(removal_order(order, self.layout, True), self.chronology)
            distinct.add(reference)
        self.assertEqual(len(distinct), 12)

    def test_every_decision_pattern(self):
        for goal in permutations(self.layout):
            for flags in product((False, True), repeat=len(goal)):
                visits = invert_pass(goal, flags)
                self.assertEqual(pass_order(visits, flags), goal)
                self.assertEqual(removal_order(visits, self.layout, True), self.chronology)

    def test_any_first_in_this_projection(self):
        proof = demonstrate(self.layout, self.chronology, [0, 2, 7])
        self.assertEqual(proof["constructive_cases"], 15)
        self.assertEqual(proof["first_slot_alternatives_per_schedule"], 5)
        self.assertEqual(proof["same_visible_order_cases"], 3)
        self.assertIsNone(proof["first_target_slot"])

    def test_reject_ambiguous_or_malformed(self):
        for bad in ([2, 2], [2, 7], [5, 2, 9, 0, 3]):
            with self.assertRaises(ValueError):
                removal_order(bad, self.layout, True)
        with self.assertRaises(ValueError):
            invert_pass([0, 1], [False])
        with self.assertRaises(ValueError):
            demonstrate(self.layout, self.chronology[::-1], [5])
        self.layout[9] = self.layout[5]
        with self.assertRaises(ValueError):
            removal_order(list(self.layout), self.layout, True)


if __name__ == "__main__":
    unittest.main()
