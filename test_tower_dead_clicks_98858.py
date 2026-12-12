from types import SimpleNamespace
import unittest

from audit_tower_dead_clicks_98858 import spans
from tower_dead_clicks_98858 import interval


class TowerTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(_eventid=1,_gameloop=0,m_unitTypeName=b"TownCannonTowerL2",
                          m_controlPlayerId=11,m_upkeepPlayerId=11),
                     dict(_eventid=4,_gameloop=81,m_unitTypeName=b"TownCannonTowerDead"),
                     dict(_eventid=2,_gameloop=113)]

    def test_strictly_inside(self):
        for tick in (0,80,81,113,114):
            self.assertIsNone(interval(self.rows,tick))
        for tick in (82,112):
            self.assertEqual(interval(self.rows,tick),("TownCannonTowerL2",11))

    def test_both_levels_but_not_standalone(self):
        self.rows[0]["m_unitTypeName"] = b"TownCannonTowerL3"
        self.assertEqual(interval(self.rows,90),("TownCannonTowerL3",11))
        for name in (b"TownCannonTowerL3Standalone",b"TownCannonTowerL2Standalone",b"TownGateL2"):
            self.rows[0]["m_unitTypeName"] = name
            self.assertIsNone(interval(self.rows,90))

    def test_no_owner_transition_or_missing_end(self):
        self.assertIsNone(interval(self.rows[:-1],90))
        self.rows.insert(2,dict(_eventid=3,_gameloop=88))
        self.assertIsNone(interval(self.rows,90))

    def test_initial_owner_and_spawn(self):
        self.rows[0]["m_upkeepPlayerId"] = 12
        self.assertIsNone(interval(self.rows,90))
        self.rows[0]["m_controlPlayerId"] = 12
        self.rows[0]["_gameloop"] = 2
        self.assertIsNone(interval(self.rows,90))

    def test_incorrect_type_transition(self):
        self.rows[1]["m_unitTypeName"] = b"TownCannonTowerL2"
        self.assertIsNone(interval(self.rows,90))

    def test_rank_and_recycle(self):
        objects = [SimpleNamespace(unit_type="Other"),SimpleNamespace(unit_type="TownCannonTowerL2")]
        state = [(0,"TownCannonTowerL2",11,True),(81,"TownCannonTowerDead",11,True),
                 (113,"TownCannonTowerDead",11,False)]
        self.assertEqual(spans(objects,{(1,1):state}),{(1 << 18) | 1:(81,113,(1 << 22) | 1)})
        state[1] = (81,"TownCannonTowerDead",12,True)
        self.assertFalse(spans(objects,{(1,1):state}))


if __name__ == "__main__":
    unittest.main()
