from collections import Counter, defaultdict
import unittest

from returning_orders_98858 import score


def order(k, tag, ability=None):
    return {"_eventid": 27, "m_sequence": k, "m_cmdFlags": 0x100108, "m_abil": ability,
            "m_otherUnit": None, "m_unitGroup": None, "m_data": {"TargetUnit": {"m_tag": tag}}}


def update(k, tag):
    return {"_eventid": 105, "m_sequence": k, "m_target": {"m_tag": tag}, "_gameloop": 90}


def manager(k, state):
    return {"_eventid": 103, "m_state": state, "m_sequence": k, "_gameloop": 90}


def counts(*rows):
    c = defaultdict(Counter)
    score(rows, c)
    return c["manager_to_order"], c["order_to_order"]


class ReturningOrderTests(unittest.TestCase):
    def test_interposed_ability_change_without_flag_change(self):
        c, _ = counts(order(1, 4), update(2, 7), manager(2, 2),
                      order(3, 5, {"m_abilLink": 21}), order(2, 8))
        self.assertEqual(c["descriptor_restored"], 1)
        self.assertEqual(c["different_descriptor_same_flags"], 1)
        self.assertEqual(c["clean_unit_tag_changed"], 1)
        self.assertEqual(c["same_key_between"], 0)

    def test_one_manager_window_despite_two_returns(self):
        c, orders = counts(order(1, 4), update(2, 7), manager(2, 2), order(3, 5),
                           order(2, 8), order(4, 6), order(2, 9))
        self.assertEqual(c["windows"], 1)
        self.assertEqual(c["further_same_key_order"], 1)
        self.assertEqual(c["clean_unit_tag_changed"], 0)
        self.assertEqual(orders["windows"], 1)
        self.assertEqual(orders["descriptor_restored"], 1)

    def test_intervening_close_and_target_matches_have_separate_counters(self):
        c, _ = counts(order(1, 4), update(2, 7), manager(2, 2), update(None, 8),
                      order(3, 5), manager(None, 0), order(2, 8), update(4, 8))
        self.assertEqual(c["changed_with_close"], 1)
        self.assertEqual(c["changed_matches_any_unkeyed"], 1)
        self.assertEqual(c["changed_matches_next_explicit"], 1)
        self.assertEqual(c["changed_next_match_same_key"], 0)
        self.assertEqual(c["clean_unit_tag_changed"], 0)

    def test_no_order_and_no_prior_target(self):
        c, _ = counts(order(1, 4), manager(2, 1), order(3, 5), order(2, 8), manager(4, 2))
        self.assertEqual(c["state_1"], 1)
        self.assertEqual(c["state_2"], 0)
        self.assertEqual(c["no_prior_same_key_record"], 1)
        self.assertEqual(c["target_pairs"], 0)

    def test_intervening_same_key_update_is_visible(self):
        _, c = counts(order(1, 4), order(2, 7), update(1, 7), order(1, 8))
        self.assertEqual(c["same_key_update_after_interposed_order"], 1)
        self.assertEqual(c["same_key_between"], 1)
        self.assertEqual(c["different_interposed_descriptor"], 0)


if __name__ == "__main__":
    unittest.main()
