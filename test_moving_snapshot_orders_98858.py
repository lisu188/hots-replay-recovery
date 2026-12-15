from copy import deepcopy
from unittest import TestCase

from hero_snapshot_orders_98858 import moving_pair, unit_observations
from moving_snapshot_controls_98858 import changed_position


def commands():
    issue = dict(m_tag=5, m_snapshotUnitLink=80, m_targetUnitFlags=111, m_timer=0,
                 m_snapshotControlPlayerId=2, m_snapshotUpkeepPlayerId=2,
                 m_snapshotPoint=dict(x=1000,y=1500,z=6000))
    update = dict(issue,m_snapshotPoint=dict(x=1300,y=2000,z=6000))
    first = dict(_eventid=27,_gameloop=18,m_data=dict(TargetUnit=issue),m_sequence=7)
    second = dict(_eventid=105,_gameloop=18,m_target=update,m_sequence=None)
    return {2:[(10,first),(11,second)]}


def inspect(stream):
    return moving_pair(unit_observations(stream),10,2,stream[2][0][1])


class MovingTests(TestCase):
    def test_keep_both_original_positions_separate(self):
        rows = commands()
        self.assertEqual(inspect(rows)["m_snapshotPoint"]["x"],1300)
        self.assertEqual(rows[2][0][1]["m_data"]["TargetUnit"]["m_snapshotPoint"]["x"],1000)
        self.assertEqual(rows,commands())

    def test_wrong_boundary(self):
        for field,value in (("_gameloop",19),("m_sequence",7),("m_sequence",0)):
            rows = commands()
            rows[2][1][1][field] = value
            self.assertIsNone(inspect(rows))
        rows = commands()
        rows[2][1] = (12,rows[2][1][1])
        self.assertIsNone(inspect(rows))
        rows = commands()
        rows[3] = [rows[2].pop()]
        self.assertIsNone(inspect(rows))

    def test_other_records(self):
        for uid in (2,3):
            rows = commands()
            rows.setdefault(uid,[]).append((12,deepcopy(rows[2][1][1])))
            self.assertIsNone(inspect(rows))
        rows = commands()
        rows[2] = rows[2][0:1]
        self.assertIsNone(inspect(rows))

    def test_frozen_metadata(self):
        for key in ("m_tag","m_timer","m_snapshotUnitLink","m_targetUnitFlags",
                    "m_snapshotControlPlayerId","m_snapshotUpkeepPlayerId"):
            rows = commands()
            a,b = rows[2][0][1]["m_data"]["TargetUnit"],rows[2][1][1]["m_target"]
            b[key] += 1
            self.assertFalse(changed_position(a,b))
            self.assertIsNone(inspect(rows))

    def test_z_alone_does_not_qualify(self):
        for delta in (0,1):
            rows = commands()
            a,b = rows[2][0][1]["m_data"]["TargetUnit"],rows[2][1][1]["m_target"]
            b["m_snapshotPoint"] = dict(a["m_snapshotPoint"],z=6000+delta)
            self.assertFalse(changed_position(a,b))
            self.assertIsNone(inspect(rows))
