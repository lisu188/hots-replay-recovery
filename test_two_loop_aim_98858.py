import unittest
from collections import Counter, defaultdict
from copy import deepcopy

from audit_two_loop_aim_98858 import reverse
from two_loop_aim_98858 import eligible, evidence, origin
from two_loop_aim_controls_98858 import intervals, score


def event(kind,tick,key=None,**fields):
    return dict(_eventid=kind,_gameloop=tick,m_sequence=key,**fields)


class TwoLoopControls(unittest.TestCase):
    def setUp(self):
        self.masked = [(5,103,None,None),(7,27,6,"tap"),(9,27,7,"P"),
                       (10,104,None,None),(11,103,None,None),(11,27,8,None)]

    def test_blind_scoring(self):
        for shape in ("P","U"):
            self.masked[2] = (9,27,7,shape)
            for value in (7,6,None):
                stats = defaultdict(Counter)
                truth = list(enumerate((None,6,7,value,value,8)))
                score(self.masked,truth,stats,{})
                record = stats["clear_"+shape+"_same"]
                self.assertEqual(record["windows"],1)
                for field in ("point","close"):
                    self.assertEqual(record["wrong_"+field],int(value == 6))
                    self.assertEqual(record["absent_"+field],int(value is None))

    def test_gap_and_held_history(self):
        for t in (6,8):
            self.masked[1] = (t,27,6,"tap")
            self.assertFalse(list(intervals(self.masked,lambda _:True)))
        self.masked[1] = (7,27,6,None)
        self.assertIn("other_",next(intervals(self.masked,lambda _:False))[-1])
        del self.masked[1]
        self.assertFalse(list(intervals(self.masked,lambda _:True)))

    def test_calibration_gate(self):
        record = {"windows":2,"points":4,"repeated_26":1,"repeated_387":1}
        data = {"summary":{"98858":{"clear_P_same":record,"clear_U_later":record}}}
        self.assertEqual(evidence(data)["P"]["closes"],2)
        for label in ("wrong_point","wrong_close","absent_point"):
            changed = deepcopy(data)
            changed["summary"]["98858"]["clear_P_same"][label] = 1
            with self.assertRaises(ValueError):
                evidence(changed)


class TwoLoopOrders(unittest.TestCase):
    def setUp(self):
        self.point = dict(x=550000,y=250000,z=32000)
        self.order = event(27,10,5,m_abil=None,m_otherUnit=None,m_unitGroup=None,
                           m_cmdFlags=0x100108,m_data={"TargetPoint":self.point})
        self.rows = [(1,event(103,5,m_state=0)),(2,event(27,6,3,m_abil={"m_abilLink":31},m_cmdFlags=256)),
                     (3,event(105,8,4)),(4,event(103,8,4,m_state=1)),(5,self.order),
                     (6,event(104,11)),(7,event(103,11,m_state=0)),
                     (8,event(104,12,6)),(9,event(103,12,6,m_state=2))]
        self.base = {5:dict(self.order,m_cmdFlags=0x80108,m_vector=None)}

    def assertBoth(self,rows,expected):
        self.assertEqual([link for _,_,link,_ in eligible(rows,self.base)],expected)
        self.assertEqual([link for _,_,link in reverse(rows,self.base)],expected)

    def test_both_paired_boundaries(self):
        self.assertBoth(self.rows,[[5,7,9,5,6,[6],[6]]])
        for j,k,v in ((1,"m_cmdFlags",0x100100),(1,"m_abil",None),(2,"m_sequence",None),
                      (3,"_gameloop",9),(5,"m_sequence",5),(6,"m_sequence",5),(7,"_gameloop",11),
                      (8,"m_state",1)):
            changed = deepcopy(self.rows)
            changed[j][1][k] = v
            with self.subTest(field=k,row=j):
                self.assertBoth(changed,[])
        for i in (0,1,2,3,5,6,7,8):
            changed = self.rows[:i]+self.rows[i+1:]
            if i == 7:
                self.assertBoth(changed,[[5,7,9,5,6,[6],[6]]])
            else:
                self.assertBoth(changed,[])

    def test_reuse_overlap_and_bare_close(self):
        self.assertBoth(self.rows+[(10,event(104,15,4))],[])
        self.assertBoth([(1,event(103,8,m_state=0))]+self.rows[4:],[])
        self.base[6] = event(104,11,5)
        self.assertBoth(self.rows,[])

    def test_unit_then_point(self):
        snap = dict(m_tag=(120<<18)|1,m_snapshotUnitLink=64,m_targetUnitFlags=111,m_timer=0,
                    m_snapshotPoint=self.point)
        self.order["m_data"] = {"TargetUnit":snap}
        new = dict(snap,m_tag=(120<<22)|1,m_snapshotUnitLink=470)
        self.base[5]["m_data"] = {"TargetUnit":new}
        self.assertBoth(self.rows,[])
        plain = self.rows[:2]+self.rows[4:-2]+[(8,event(27,11,6,m_abil={},m_cmdFlags=256))]
        plain[1][1]["_gameloop"] = 8
        self.assertBoth(plain,[[5,7,8,5,6,[6],[6]]])
        self.assertEqual(origin(self.order,self.base[5]),self.point)
        new["m_tag"] += 1
        with self.assertRaises(ValueError):
            origin(self.order,self.base[5])


if __name__ == "__main__":
    unittest.main()
