from collections import Counter, defaultdict
from unittest import TestCase, main
from unittest.mock import patch

from audit_unit_point_runs_98858 import recover
from unit_point_controls_98858 import score, windows
from unit_point_runs_98858 import runs, target_life


class MaskedTests(TestCase):
    def setUp(self):
        self.masked = [(1,27,6,None),(4,27,7,"U"),(5,104,None,None),
                       (6,103,None,None),(7,27,8,"P")]

    def test_child_values_only_in_score(self):
        for point,close in ((7,7),(9,8),(7,None)):
            stats = defaultdict(Counter)
            score(self.masked,list(enumerate((6,7,point,close,8))),stats,{})
            self.assertEqual(stats["spaced"]["windows"],1)
            self.assertEqual(stats["spaced"]["wrong_point"],int(point != 7))
            self.assertEqual(stats["spaced"]["wrong_close"],int(close == 8))
            self.assertEqual(stats["spaced"]["absent_close"],int(close is None))

    def test_unrelated_windows(self):
        for i,event in ((1,(4,27,7,"P")),(2,(5,105,None,None)),(3,(6,28,None,None)),
                        (4,(6,27,8,"U")),(4,(7,27,8,None)),(4,(7,27,9,"U"))):
            rows = list(self.masked)
            rows[i] = event
            self.assertFalse(list(windows(rows)))

    def test_shorter_separation_is_scored_separately(self):
        self.masked[0] = 2,103,None,None
        stats = defaultdict(Counter)
        score(self.masked,list(enumerate((6,7,6,7,8))),stats,{})
        self.assertNotIn("spaced",stats)
        self.assertEqual(stats["gap2"]["wrong_point"],1)


def event(k,t,key=None):
    return dict(_eventid=k,_gameloop=t,m_sequence=key,_userid={"m_userId":1})


class RunTests(TestCase):
    def setUp(self):
        self.snap = dict(m_tag=(3<<18)+2,m_snapshotUnitLink=64,m_snapshotControlPlayerId=1,
                         m_snapshotUpkeepPlayerId=1,m_targetUnitFlags=111,m_timer=0,
                         m_snapshotPoint=dict(x=1000,y=500,z=4096))
        issue = dict(event(27,4,7),m_cmdFlags=0x100108,m_data={"TargetUnit":self.snap},
                     m_abil=None,m_unitGroup=None,m_otherUnit=None)
        self.items = [(0,dict(event(103,1),m_state=1)),(2,issue),
                      (4,dict(event(104,5),m_target=dict(x=1300,y=500,z=1))),
                      (5,dict(event(103,6),m_state=0)),(7,event(105,7,8)),
                      (8,dict(event(103,7,8),m_state=2))]
        snap = dict(self.snap,m_tag=(3<<22)+2,m_snapshotUnitLink=470)
        self.parent = {2:dict(issue,m_data={"TargetUnit":snap},m_cmdFlags=0x80108,m_vector=None)}

    def trace(self):
        tracks = defaultdict(list)
        for i,r in self.parent.items():
            tracks[r["m_sequence"]].append(i)
        forward = [link for seq,link in runs(self.items,self.parent,tracks)]
        _,_,reverse,_ = recover({1:self.items},self.parent)
        self.assertEqual(forward,reverse)
        return forward

    def test_boundary_forms(self):
        for k in (105,104):
            self.items[4][1]["_eventid"] = k
            self.assertEqual(self.trace(),[[2,5,8,7,8,[4],[4]]])
        self.items.pop(4)
        self.assertTrue(self.trace())

    def test_reuse_reset_or_keyed_update(self):
        for k,q in ((27,7),(27,8),(105,7),(104,8)):
            self.items.append((10,event(k,8,q)))
            self.assertFalse(self.trace())
            self.items.pop()
        self.items.insert(2,(3,event(101,4)))
        self.assertFalse(self.trace())
        self.items.pop(2)
        self.items[2][1]["m_sequence"] = 7
        self.assertFalse(self.trace())

    def test_no_partial_updates(self):
        self.parent[4] = dict(self.items[2][1],m_sequence=7)
        self.assertFalse(self.trace())
        self.parent.pop(4)
        self.items[0][1]["_gameloop"] = 2
        self.assertFalse(self.trace())

    def test_anchor_mismatch_and_nonadjacent_boundary(self):
        self.parent[2]["m_data"]["TargetUnit"]["m_tag"] += 1
        with self.assertRaises(ValueError):
            self.trace()
        self.items[4] = 6,self.items[4][1]
        self.assertFalse(self.trace())

    def test_uninterrupted_target_life(self):
        states = {(3,2):[(0,"HeroFaerieDragon",1,True)]}
        with patch("unit_point_runs_98858.heights",return_value=(0,)):
            self.assertEqual(target_life(self.snap,4,6,states,{},[0,1]),"HeroFaerieDragon")
            with self.assertRaises(ValueError):
                target_life(self.snap,4,6,states,{(3,2):[(6,8)]},[0,1])
            states[3,2].append((5,"HeroFaerieDragon",1,False))
            with self.assertRaises(ValueError):
                target_life(self.snap,4,6,states,{},[0,1])


if __name__ == "__main__":
    main()
