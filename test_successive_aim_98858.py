import unittest
from collections import Counter, defaultdict
from copy import deepcopy

from audit_successive_aim_98858 import reverse
from successive_aim_98858 import calibration, windows_for_user
from successive_aim_controls_98858 import score


def event(kind,tick,key=None,**fields):
    return dict(_eventid=kind,_gameloop=tick,m_sequence=key,**fields)


def ability(tick,key,flags):
    return event(27,tick,key,m_abil={"m_abilLink":490},m_cmdFlags=flags,
                 m_unitGroup=None,m_otherUnit=None,m_data={"None":None})


class SuccessiveAim(unittest.TestCase):
    def setUp(self):
        order = event(27,8,7,m_cmdFlags=0x100108,m_data={"TargetPoint":dict(x=100000,y=220000,z=12000)},
                      m_unitGroup=None,m_otherUnit=None,m_abil=None)
        self.base = {5:dict(order,m_cmdFlags=0x80108,m_vector=None)}
        self.held = [(1,event(103,2,m_state=0)),(2,ability(4,5,0x100)),(3,ability(6,6,0x100100)),
                     (4,event(103,8,m_state=0)),(5,order),(6,event(104,8)),(7,event(104,9)),
                     (8,event(103,9,m_state=0)),(9,event(104,9,8)),(10,event(103,9,8,m_state=2))]
        self.tap = self.held[:2]+[(3,event(105,6,6)),(4,event(103,6,6,m_state=1))]+self.held[4:8]+[
            (9,ability(10,9,0x200100))]

    def both(self,rows,expected):
        self.assertEqual([link for _,_,link,_ in windows_for_user(rows,self.base)],expected)
        self.assertEqual([link for _,_,link in reverse(rows,self.base)],expected)

    def test_explicit_hold_then_two_closes(self):
        self.both(self.held,[[5,8,10,7,8,[6,7],[6,7]]])
        self.both(self.held[:1]+self.held[2:],[[5,8,10,7,8,[6,7],[6,7]]])
        for j,k,v in ((1,"m_cmdFlags",0x100100),(2,"m_cmdFlags",0x200100),(2,"m_sequence",4),
                      (2,"m_data",{"TargetPoint":{}}),(2,"m_otherUnit",23),(3,"m_state",1),
                      (5,"m_sequence",7),(7,"m_sequence",7),(8,"_gameloop",10)):
            changed = deepcopy(self.held)
            changed[j][1][k] = v
            with self.subTest(field=k,row=j):
                self.both(changed,[])
        self.both(self.held[1:],[])

    def test_skip_not_filled(self):
        self.both(self.tap,[[5,8,9,7,9,[6,7],[6,7]]])
        self.both(self.held[:8]+self.tap[8:],[[5,8,9,7,9,[6,7],[6,7]]])
        for key in (8,10,11):
            self.both(self.tap[:8]+[(9,ability(10,key,0x100))],[])
        for key in (6,7,8,9):
            self.both(self.tap+[(10,event(104,11,key))],[])
        self.base[9] = ability(10,8,0x100)
        self.assertFalse(list(windows_for_user(self.tap,self.base)))
        with self.assertRaises(ValueError):
            list(reverse(self.tap,self.base))

    def test_intervening_boundaries_block(self):
        for row in (event(103,8,m_state=0),event(103,8,8,m_state=2),event(105,8),event(28,8),event(102,8)):
            self.both(self.tap[:6]+[(99,row)]+self.tap[6:],[])
        self.both(self.tap[:3]+self.tap[4:],[])
        self.both(self.tap[:2]+self.tap[3:],[])

    def test_only_close_missing(self):
        self.base[6] = event(104,8,7)
        self.base[7] = event(104,9,7)
        self.both(self.tap,[[5,8,9,7,9,[6,7],[]]])
        self.base[8] = event(103,9,7,m_state=0)
        self.both(self.tap,[])


class SuccessiveCalibration(unittest.TestCase):
    def test_masked_gap(self):
        masked = [(1,103,None,None),(2,27,6,"tap"),(3,27,7,"P"),
                  (3,104,None,None),(4,103,None,None),(4,27,9,None)]
        stats = defaultdict(Counter)
        truth = list(enumerate((None,6,7,8,6,9)))
        score(masked,truth,stats,{})
        m = stats["after_tap_1_2"]
        self.assertEqual((m["wrong_point"],m["wrong_close"],m["reported_in_gap"]),(1,1,1))
        score(masked+[(6,27,8,None)],truth+[(6,8)],stats,{})
        self.assertEqual(m["windows"],1)

    def test_earlier_close_independent(self):
        masked = [(1,103,None,None),(2,27,6,None),(3,103,None,None),(3,27,7,"P"),
                  (3,104,None,None),(4,103,None,None),(4,27,8,None)]
        stats = defaultdict(Counter)
        score(masked,list(enumerate((None,6,5,7,7,7,8))),stats,{})
        m = stats["fresh_close_0_1"]
        self.assertEqual((m["wrong_prior_close"],m["wrong_close"],m["wrong_point"]),(1,0,0))

    def test_evidence_gate(self):
        evidence = {f"{label}_{gap}_{delta}":dict(windows=2,points=4,checked_close=2)
                    for label,delta in (("after_tap",2),("held_close",1),("held_close",2)) for gap in range(4)}
        data = {"summary":{"98858":evidence}}
        evidence["held_close_1_1"]["wrong_prior_close"] = 1
        self.assertEqual(calibration(data)["held_close_1"]["prior_close_errors"],1)
        for error in ("absent_point","wrong_point","wrong_close","reported_in_gap"):
            changed = deepcopy(data)
            changed["summary"]["98858"]["after_tap_3_2"][error] = 1
            with self.assertRaises(ValueError):
                calibration(changed)


if __name__ == "__main__":
    unittest.main()
