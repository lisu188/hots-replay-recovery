from collections import Counter
import unittest

import fire_record_checks_98858 as checks

MOVE, CAST = 0x100108, 0x100


def event(kind, loop, user=1, **values):
    return {"_eventid": kind, "_gameloop": loop, "_userid": {"m_userId": user}, **values}


def order(loop, key, link=None, x=0, user=1, flags=None):
    ability = None if link is None else {"m_abilLink": link, "m_abilCmdIndex": 0, "m_abilCmdData": None}
    return event(27, loop, user, m_sequence=key, m_cmdFlags=flags or (MOVE if link is None else CAST), m_abil=ability,
                 m_otherUnit=None, m_unitGroup=None, m_data={"TargetPoint": {"x": x, "y": 0, "z": 0}})


def state(loop, value, key=None, user=1):
    return event(103, loop, user, m_state=value, m_sequence=key)


def point(loop, x, key=None):
    return event(104, loop, m_sequence=key, m_target={"x": x, "y": 0, "z": 0})


class Checks(unittest.TestCase):
    def test_a_later_full_order_shows_what_a_number_stands_for(self):
        held = 0x100100
        rows = [order(1, 1), order(2, 2, 40, flags=held), state(3, 2, 3), order(4, 4), order(5, 3, 40, flags=held)]
        self.assertEqual(checks.meaning(rows), {
            "compared": 1, "same_as/last_full_order": 1, "same_as/full_order_before_the_last": 0,
            "same_as/full_order_with_the_next_smaller_number": 1})
        # An older order under a greater number separates the rule from its neighbours.
        rows = [order(1, 1), order(2, 5, 40, flags=held), order(3, 1), state(4, 2, 6), order(5, 6)]
        self.assertEqual(checks.meaning(rows), {
            "compared": 1, "same_as/last_full_order": 1, "same_as/full_order_before_the_last": 0,
            "same_as/full_order_with_the_next_smaller_number": 0})
        self.assertEqual(checks.meaning([order(1, 1), state(2, 2, 2), order(3, 2, 40)])["same_as/last_full_order"], 0)
        # Another player, a reset and an unnumbered record are never compared.
        for rows in ([order(1, 1), state(2, 2, 2), order(3, 2, user=2)], [order(1, 1), state(2, 2, None), order(3, 2)],
                     [order(1, 1), state(2, 2, 2), event(25, 3), order(4, 2)]):
            self.assertFalse(checks.meaning(rows))

    def test_recorded_moves(self):
        rows = [order(1, 1, x=0), point(2, 300, 2), state(2, 2, 2), point(3, 400), point(4, 700, 3), state(4, 2, 3), state(5, 2, 4)]
        self.assertEqual(checks.moves(rows), ({"ordinary/point_recorded": 2, "ordinary/point_recorded_within_256": 0,
                                               "ordinary/point_not_recorded": 1}, 300 ** 2))
        ability = [order(1, 1, 9, x=5), point(2, 5, 2), state(2, 1, 2)]
        self.assertEqual(checks.moves(ability), ({"ability/point_recorded": 1, "ability/point_recorded_within_256": 1}, None))
        unit = event(105, 2, m_sequence=2, m_target={"m_tag": 5})
        rows = [order(1, 1), unit, state(2, 2, 2), dict(unit, m_sequence=3), state(2, 2, 3), dict(unit, m_target={"m_tag": 6}), state(2, 2, 4)]
        self.assertEqual(checks.moves(rows), ({"unit_target_recorded": 3, "unit_target_recorded_again_unchanged": 1}, None))
        self.assertEqual(checks.moves([order(1, 1), event(101, 2), state(3, 2, 2)]), ({}, None))

    def test_creating_abilities_are_learned_from_full_orders(self):
        learn = [(True, 5, ["Nest"])] * 11 + [(True, 5, [])] + [(True, 6, ["Rare"])] * 9
        found = checks.abilities([learn, [(False, 5, ["Nest"]), (False, 5, []), (False, 6, ["Rare"]), (False, 7, ["Nest"])]])
        self.assertEqual(found, {"5": dict(units=["Nest"], full_orders=12, full_orders_that_created=11,
                                           fire_records=2, fire_records_that_created=1)})

    def test_grammar_and_summary(self):
        good, bad = [order(1, 1), state(2, 0)], [order(1, 1, 9), point(2, 5)]
        self.assertEqual([checks.grammar(rows) for rows in (good, bad)], ["accepted", "Record without a held current command"])
        parts = [dict(meaning=Counter(compared=2, wrong=0), moves={"a": 1}, nearest=n, grammar=g)
                 for n, g in ((None, "accepted"), (90000, "accepted"), (70000, "other"))]
        summary = checks.summary(parts)
        self.assertEqual((summary["later_full_order"], summary["targets"], summary["smallest_squared_move_of_an_ordinary_order"],
                          summary["grammar"]), ({"compared": 6, "wrong": 0}, {"a": 3}, 70000, {"accepted": 2, "other": 1}))


if __name__ == "__main__":
    unittest.main()
