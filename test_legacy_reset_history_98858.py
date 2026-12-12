from collections import Counter, defaultdict
import unittest

from legacy_reset_history_98858 import score


def event(kind, loop, seq=None, **fields):
    return {"_eventid": kind, "_gameloop": loop, "m_sequence": seq, **fields}


def order(k, t, flags=0x100108):
    return event(27, t, k, m_cmdFlags=flags, m_abil=None, m_otherUnit=None, m_unitGroup=None,
                 m_data={"TargetPoint": {"x": t}})


def window(*rows):
    totals = defaultdict(Counter)
    score(rows, 41810, totals)
    return totals


class ResetHistoryTests(unittest.TestCase):
    def test_equal_with_or_without_reset(self):
        for middle, count in (([], 0), ([event(101, 2), event(102, 3), event(25, 4)], 1)):
            c = window(order(1, 1), *middle, order(4, 5))["adjacent_orders"]
            self.assertEqual(c["equal"], 1)
            self.assertEqual(c["equal_leave_join_reset"], count)
            self.assertEqual(c["equal_ends_in_reset"], count)
            self.assertEqual(c["equal_loop_gap_4"], 1)
            self.assertEqual(c["equal_key_delta_3"], 1)

    def test_return_and_missing_same_prefix(self):
        prefix = [order(1, 1), event(104, 2), event(103, 2, m_state=0),
                  event(104, 3, 2, m_target={"x": 3}), event(103, 3, 2, m_state=2)]
        a = window(*prefix)["point_never_issued_ordinary"]
        b = window(*prefix, order(3, 4, 0x10a), order(2, 5))["point_returns_ordinary"]
        self.assertEqual(a["strict"], 1)
        self.assertEqual(b["strict"], 1)
        self.assertEqual(b["strict_changed_descriptor"], 0)
        self.assertEqual(b["strict_changed_target"], 1)

    def test_selection_and_group_changes_stay_visible(self):
        c = window(order(1, 1), event(28, 1), event(103, 2, m_state=0),
                   event(104, 3, 2, m_target={"x": 3}), event(103, 3, 2, m_state=2),
                   event(29, 4), order(2, 5, 0x110108))["point_returns_ordinary"]
        self.assertEqual(c["before_28"], 1)
        self.assertEqual(c["after_29"], 1)
        self.assertEqual(c["changed_descriptor"], 1)
        self.assertEqual(c["strict"], 0)

    def test_no_prior_and_prior_order_have_separate_counters(self):
        c = window(event(103, 1, 1, m_state=2), order(2, 3), event(103, 4, 2, m_state=2))
        self.assertEqual(c["keyed_state2_never_issued"]["no_prior_order"], 1)
        self.assertEqual(c["keyed_state2_prior_order"]["records"], 1)

    def test_no_gap_excluded_and_modifier_not_ordinary(self):
        c = window(order(1, 1, 0x110108), event(103, 3, m_state=0),
                   event(104, 3, 2, m_target={"x": 3}), event(103, 3, 2, m_state=2))
        self.assertEqual(c["point_never_issued_other"]["after_close"], 1)
        self.assertEqual(c["point_never_issued_other"]["gap"], 0)


if __name__ == "__main__":
    unittest.main()
