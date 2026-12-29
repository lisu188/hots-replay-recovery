import unittest

import living_bomb_bug_41810 as bug

HERO, MINION, OTHER = 7 << 18 | 1, 8 << 18 | 1, 9 << 18 | 1


def born(loop, tag, name, player):
    return dict(_eventid=1, _gameloop=loop, m_unitTagIndex=tag >> 18, m_unitTagRecycle=tag & 0x3FFFF, m_unitTypeName=name, m_controlPlayerId=player)


def died(loop, tag):
    return dict(_eventid=2, _gameloop=loop, m_unitTagIndex=tag >> 18, m_unitTagRecycle=tag & 0x3FFFF)


def event(loop, number, user=3, **fields):
    return dict(_eventid=number, _gameloop=loop, _userid={"m_userId": user}, **fields)


def order(loop, ability, unit=None, user=3):
    return event(loop, 27, user, m_abil=ability and {"m_abilLink": ability}, m_data={"TargetUnit": {"m_tag": unit}} if unit else {"None": None})


def again(loop, unit=None):
    target = [event(loop, 105, m_target={"m_tag": unit})] if unit else []
    return target + [event(loop, 103, m_state=1)]


TRACKER = [dict(_eventid=9, _gameloop=0, m_playerId=4, m_userId=3), dict(_eventid=9, _gameloop=0, m_playerId=5, m_userId=4),
           born(0, HERO, b"HeroKaelthas", 4), born(0, OTHER, b"HeroNova", 5), born(0, MINION, b"FootmanMinion", 12), born(0, 10 << 18 | 1, b"HeroKaelthas", 12),
           died(90, HERO), died(120, HERO), died(280, MINION), died(400, HERO)]


class LivingBombTests(unittest.TestCase):
    def inspect(self, *game, tracker=TRACKER):
        (row,) = bug.inspect(game, tracker)
        return row

    def test_the_trait_and_the_next_death(self):
        row = self.inspect(order(95, bug.BOMB, MINION), order(100, bug.TRAIT), order(110, None), order(120, bug.BOMB, MINION), order(300, bug.TRAIT))
        self.assertEqual((row["player"], row["trait_orders"], row["first_trait_order"], row["next_death"]), (4, 2, 100, 120))
        self.assertEqual((row["living_bomb_orders"], row["after_that_death"]), (2, 1))
        self.assertEqual(self.inspect(order(90, bug.TRAIT))["next_death"], 90)

    def test_repeated_orders_count_with_their_own_target(self):
        row = self.inspect(order(200, bug.BOMB, MINION), *again(204, OTHER), event(205, 103, m_state=0), *again(206))
        self.assertEqual((row["living_bomb_orders"], row["units"], row["most_units_within_10_seconds"]), (3, 2, 2))
        self.assertEqual((row["trait_orders"], row["first_trait_order"], row["next_death"], row["after_that_death"]), (0, None, None, 0))

    def test_a_point_replaces_the_unit(self):
        row = self.inspect(order(200, bug.BOMB, MINION), event(204, 104, m_target={"x": 1}), event(204, 103, m_state=1))
        self.assertEqual((row["living_bomb_orders"], row["units"], row["most_units_within_10_seconds"]), (2, 1, 1))

    def test_the_window_is_one_cooldown(self):
        near = self.inspect(order(200, bug.BOMB, MINION), order(359, bug.BOMB, OTHER))
        far = self.inspect(order(200, bug.BOMB, MINION), order(360, bug.BOMB, OTHER))
        self.assertEqual((near["most_units_within_10_seconds"], far["most_units_within_10_seconds"]), (2, 1))
        row = self.inspect(*(order(loop, bug.BOMB, MINION) for loop in (0, 100, 160, 319, 320)))
        self.assertEqual((near["possible_with_cooldown"], far["possible_with_cooldown"], row["possible_with_cooldown"]), (1, 2, 3))

    def test_deaths_soon_after_the_first_bomb(self):
        for loop, dead in ((199, 0), (200, 1), (280, 1), (281, 0)):
            with self.subTest(loop):
                self.assertEqual(self.inspect(order(loop, bug.BOMB, MINION))["units_dead_within_5_seconds"], dead)
        self.assertEqual(self.inspect(order(150, bug.BOMB, MINION), order(210, bug.BOMB, MINION))["units_dead_within_5_seconds"], 0)

    def test_other_players_and_heroes_are_ignored(self):
        row = self.inspect(order(200, bug.BOMB, MINION, user=4), order(210, bug.TRAIT, user=4))
        self.assertEqual((row["living_bomb_orders"], row["trait_orders"], row["most_units_within_10_seconds"]), (0, 0, 0))
        self.assertEqual(list(bug.inspect([], [e for e in TRACKER if e.get("m_unitTypeName") != b"HeroKaelthas"])), [])


if __name__ == "__main__":
    unittest.main()
