from collections import Counter, defaultdict
import unittest

from legacy_unit_history_98858 import score


def event(kind, loop, seq=None, **fields):
    return {"_eventid": kind, "_gameloop": loop, "m_sequence": seq, **fields}


def order(k, t, flags=0x100108, ability=None, tag=1):
    return event(27, t, k, m_cmdFlags=flags, m_abil=ability, m_otherUnit=None, m_unitGroup=None,
                 m_data={"TargetUnit": {"m_tag": tag, "m_timer": t}})


def unit(k, t):
    return event(105, t, k, m_target={"m_tag": 1, "m_timer": 4})


def counts(*rows, build=41810):
    c = defaultdict(Counter)
    score(rows, build, c)
    return c


class LegacyUnitTests(unittest.TestCase):
    def test_explicit_and_queue_are_separate(self):
        for flags, ability, kind in [(0x100, {"m_abilLink": 3}, "explicit"), (0x10a, None, "other")]:
            result = counts(order(1, 1, flags, ability), unit(2, 2), event(103, 2, 2, m_state=1))
            self.assertEqual(result["state1_" + kind + "_never_issued"]["records"], 1)
            self.assertEqual(result["coverage"]["unit_state1_prior_0x10a"], int(flags == 0x10a))

    def test_strict_changed_tag_same_descriptor(self):
        c = counts(order(1, 1), event(103, 2, m_state=0), unit(2, 3), event(103, 3, 2, m_state=2),
                   order(3, 4, 0x10a), order(2, 5, tag=7))["state2_ordinary_returns"]
        self.assertEqual(c["strict_return_different_tag"], 1)
        self.assertEqual(c["strict_changed_descriptor"], 0)

    def test_selection_and_descriptor_change(self):
        c = counts(order(1, 1), event(28, 1), event(103, 2, m_state=0), unit(2, 3),
                   event(103, 3, 2, m_state=2), event(29, 4), order(2, 5, 0x110108))["state2_ordinary_returns"]
        self.assertEqual(c["changed_descriptor"], 1)
        self.assertEqual(c["return_same_tag_new_snapshot"], 1)
        self.assertEqual(c["before_28"], 1)
        self.assertEqual(c["after_29"], 1)
        self.assertEqual(c["strict"], 0)

    def test_same_loop_and_key_required(self):
        c = counts(order(1, 1), unit(2, 2), event(103, 3, 2, m_state=2),
                   unit(3, 4), event(103, 4, 4, m_state=2))
        self.assertEqual(c["coverage"]["paired"], 0)

    def test_transition_intervening_explicit_order(self):
        c = counts(order(1, 1, 0x80108), order(2, 2, 0x100, {"m_abilLink": 7}),
                   unit(1, 3), build=66488)["transition"]
        self.assertEqual(c["earlier_ordinary"], 1)
        self.assertEqual(c["latest_descriptor_differs"], 1)
        self.assertEqual(c["latest_explicit"], 1)


if __name__ == "__main__":
    unittest.main()
