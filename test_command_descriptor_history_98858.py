from collections import Counter
import unittest

from command_descriptor_history_98858 import receipt, score


def issue(seq, flags, ability=None, tag=1):
    return {"_eventid": 27, "m_sequence": seq, "m_cmdFlags": flags, "m_abil": ability,
            "m_otherUnit": None, "m_unitGroup": None, "m_data": {"TargetUnit": {"m_tag": tag}}}


def manager(seq, state):
    return {"_eventid": 103, "m_sequence": seq, "m_state": state}


class DescriptorHistoryTests(unittest.TestCase):
    def test_physical_prior_and_smaller_key_disagree(self):
        rows = [issue(1, 0x100), issue(4, 0x100108), manager(2, 2), manager(None, 2),
                issue(2, 0x100108, tag=4)]
        c = Counter()
        score(rows, 20, c)
        self.assertEqual(c["wrong_state_from_physical_prior"], 0)
        self.assertEqual(c["wrong_state_from_earlier_smaller_key"], 1)
        self.assertEqual(c["later_equal_descriptor"], 1)
        self.assertEqual(c["later_different_m_data"], 1)
        self.assertEqual(c["unkeyed"], 1)

    def test_same_flags_and_different_ability(self):
        rows = [issue(1, 0x100, {"m_abilLink": 3}), manager(2, 1),
                issue(2, 0x100, {"m_abilLink": 4})]
        c = Counter()
        score(rows, 20, c)
        self.assertEqual(c["flags_equal"], 1)
        self.assertEqual(c["descriptor_equal"], 0)
        self.assertEqual(c["later_different_m_abil"], 1)
        self.assertEqual(c["later_equal_descriptor"], 0)

    def test_wrong_bit_and_missing_order_remain_visible(self):
        rows = [manager(1, 1), issue(2, 0x80108), manager(3, 1)]
        c = Counter()
        score(rows, 19, c)
        self.assertEqual(c["no_prior_order"], 1)
        self.assertEqual(c["wrong_state_from_physical_prior"], 1)
        self.assertEqual(c["key_never_issued"], 1)

    def test_matching_flanks_do_not_prove_hidden_unit(self):
        rows = [issue(1, 0x80108), manager(None, 0), issue(2, 0x80108, tag=9),
                {"_eventid": 105, "m_sequence": 2, "m_target": {"m_tag": 1}}]
        c = Counter()
        score(rows, 19, c)
        self.assertEqual(c["masked_unit_repeat"], 1)
        self.assertEqual(c["masked_unit_wrong_tag_or_kind"], 1)

    def test_reject_altered_fingerprint(self):
        with self.assertRaisesRegex(ValueError, "Unrecognized reference receipt"):
            receipt("public-sequence-transition.json", "0" * 64)


if __name__ == "__main__":
    unittest.main()
