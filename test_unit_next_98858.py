"""Negative checks for the detached unit-target comparison."""
import unittest

from unit_next_98858 import right,identical
from unit_next_controls_98858 import windows,score

ROWS = [(0,103,None,0),(3,27,8,None),(4,105,None,None),(5,104,None,None),
        (6,103,None,0),(7,27,9,None)]
PAIR = [(41,dict(_eventid=103,_gameloop=6,m_state=0,m_sequence=None)),
        (42,dict(_eventid=105,_gameloop=7,m_sequence=9)),
        (43,dict(_eventid=103,_gameloop=7,m_state=2,m_sequence=9))]


class UnitNext(unittest.TestCase):
    def test_masking_and_mixed_errors(self):
        shape = ('U',(11,12,13),(111,0,123,456))
        rows = [(i,t,k,q if k==27 else 8,shape if k!=104 else ('P',),s)
                for i,(t,k,q,s) in enumerate(ROWS)]
        rows[3] = (3,5,104,7,('P',),None)
        counts = score(rows,lambda row:row[4],lambda row:None)
        self.assertEqual(counts["spaced_runs"],1)
        self.assertEqual(counts["spaced_wrong_point"],1)
        self.assertEqual(counts["spaced_identical"],1)
        self.assertEqual(counts["spaced_wrong_unit"],0)

    def test_right_boundary(self):
        self.assertEqual(right(PAIR,0,9),('paired',2))
        self.assertIsNone(right(PAIR,0,8))
        self.assertIsNone(right(PAIR[:-1],0,9))
        self.assertIsNone(right(PAIR[:2]+[(44,PAIR[-1][1])],0,9))
        for change in (dict(m_state=1),dict(m_sequence=8),dict(_gameloop=8)):
            self.assertIsNone(right(PAIR[:2]+[(43,dict(PAIR[-1][1],**change))],0,9))

    def test_no_intervening_manager_or_reset(self):
        self.assertEqual(list(windows(ROWS)),[(1,4,8,3)])
        for k in (25,27,28,29,101,102,103):
            self.assertFalse(list(windows(ROWS[:3]+[(4,k,4,1)]+ROWS[3:])))

    def test_repeated_keys_and_same_loop(self):
        for row in [(1,27,8,None),(2,27,9,None),(2,27,11,None)]:
            self.assertFalse(list(windows([row]+ROWS)))
        self.assertFalse(list(windows(ROWS[:-1]+[(6,27,9,None)])))

    def test_point_only_excluded(self):
        self.assertFalse(list(windows(ROWS[:2]+ROWS[3:])))

    def test_tag_equality_insufficient(self):
        old = dict(m_targetUnitFlags=111,m_timer=0,m_tag=17,m_snapshotControlPlayerId=2,
                   m_snapshotUpkeepPlayerId=2,m_snapshotUnitLink=3,m_snapshotPoint=(10,11,12))
        cur = dict(old,m_snapshotUnitLink=4)
        self.assertTrue(identical(old,old,cur,cur))
        self.assertFalse(identical(old,dict(old,m_snapshotPoint=(10,11,13)),cur,cur))
        self.assertFalse(identical(old,old,dict(cur,m_snapshotUpkeepPlayerId=3),cur))
        zero = dict(old,m_tag=0)
        self.assertFalse(identical(zero,zero,cur,cur))


if __name__=="__main__":
    unittest.main()
