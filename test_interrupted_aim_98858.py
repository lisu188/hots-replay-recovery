import unittest
from collections import Counter, defaultdict
from copy import deepcopy

from audit_interrupted_aim_98858 import reverse
from interrupted_aim_98858 import calibration, source_point, windows_for_user
from interrupted_aim_controls_98858 import score


def event(kind,tick,key=None,**fields):
    return dict(_eventid=kind,_gameloop=tick,m_sequence=key,**fields)


class MaskedAim(unittest.TestCase):
    def test_bad_labels_are_counted(self):
        masked = [(2,103,None,None),(4,27,3,"tap"),(6,27,4,"U"),
                  (6,104,None,None),(7,103,None,None),(7,27,5,"tap")]
        truth = list(enumerate((None,3,4,8,7,5)))
        agg = defaultdict(Counter)
        score(masked,truth,agg,{})
        self.assertEqual(agg["after_explicit_U_2_closed"],
                         Counter(windows=1,points=1,max_points=1,wrong_point=1,wrong_close=1,explicit_next=1))
        del masked[4],truth[4]
        score(masked,truth,agg,{})
        self.assertEqual(agg["after_explicit_U_2_interrupted"],
                         Counter(windows=1,points=1,max_points=1,wrong_point=1,explicit_next=1))

    def test_prefix_partition_and_missing_close(self):
        masked = [(2,103,None,None),(3,27,3,"P"),(3,104,None,None),(3,103,None,None),(3,27,4,"tap")]
        agg = defaultdict(Counter)
        score(masked,list(enumerate((None,3,3,None,4))),agg,{})
        self.assertEqual(agg["after_close_P_1_closed"]["absent_close"],1)
        masked[0] = (2,27,2,None)
        score(masked,list(enumerate((2,3,3,2,4))),agg,{})
        self.assertEqual(agg["other_P_1_closed"]["wrong_close"],1)

    def test_calibration_rejects_counterexamples(self):
        rows = {f"after_explicit_{s}_2_{m}":dict(windows=3,points=8,explicit_next=1)
                for s in ("P","U") for m in ("closed","interrupted")}
        rows["after_explicit_U_2_closed"]["absent_close"] = 1
        data = {"summary":{"98858":rows}}
        self.assertEqual(calibration(data)["U_closed"]["closes"],2)
        for error in ("wrong_point","wrong_close","absent_point"):
            changed = deepcopy(data)
            changed["summary"]["98858"]["after_explicit_U_2_closed"][error] = 1
            with self.assertRaises(ValueError):
                calibration(changed)


class InterruptedAim(unittest.TestCase):
    def setUp(self):
        self.point = dict(x=550000,y=250000,z=32000)
        self.order = event(27,6,5,m_abil=None,m_otherUnit=None,m_unitGroup=None,
                           m_cmdFlags=0x100108,m_data={"TargetPoint":self.point})
        after = event(27,8,6,m_abil={"m_abilLink":571},m_cmdFlags=0x200100,m_otherUnit=None,m_unitGroup=None)
        self.rows = [(1,event(103,2,m_state=0)),(2,event(27,4,3,m_abil={"m_abilLink":572},m_cmdFlags=256)),
                     (3,event(105,5,4)),(4,event(103,5,4,m_state=1)),(5,self.order),
                     (6,event(104,7)),(7,event(104,8)),(8,after)]
        self.base = {5:dict(self.order,m_cmdFlags=0x80108,m_vector=None),8:dict(after)}

    def assertBoth(self,rows,expected):
        self.assertEqual([link for _,_,link in windows_for_user(rows,self.base)],expected)
        self.assertEqual([link for _,_,link in reverse(rows,self.base)],expected)

    def test_interrupt_and_retained_point(self):
        self.assertBoth(self.rows,[[5,None,8,5,6,[6,7],[6,7]]])
        self.base[6] = event(104,7,5)
        self.assertBoth(self.rows,[[5,None,8,5,6,[6,7],[7]]])
        self.base[7] = event(104,8,5)
        self.assertBoth(self.rows,[])
        self.base[6]["m_sequence"] = 4
        del self.base[7]
        self.assertBoth(self.rows,[])

    def test_no_interruption_without_next_projected_tap(self):
        for i,k,v in ((1,"m_cmdFlags",0x100100),(2,"m_sequence",None),(3,"_gameloop",6),
                      (5,"m_sequence",5),(7,"m_abil",None),(7,"m_cmdFlags",0x100100)):
            changed = deepcopy(self.rows)
            changed[i][1][k] = v
            with self.subTest(field=k,row=i):
                self.assertBoth(changed,[])
        self.assertBoth(self.rows[1:],[])
        self.assertBoth(self.rows[:1]+self.rows[4:],[])
        self.assertBoth(self.rows+[(9,event(104,9,4))],[])
        changed = deepcopy(self.rows)
        changed[7][1]["m_sequence"] = 7
        with self.assertRaises(ValueError):
            list(reverse(changed,self.base))
        self.base[8]["m_sequence"] = 7
        self.assertBoth(changed,[])
        del self.base[8]
        self.assertBoth(self.rows,[])

    def test_close_then_activation(self):
        del self.base[8]
        closed = self.rows[:-1]+[(8,event(103,8,m_state=0)),(9,event(104,8,6)),(10,event(103,8,6,m_state=2))]
        self.assertBoth(closed,[[5,8,10,5,6,[6,7],[6,7]]])
        self.assertBoth(closed[:8]+closed[-1:],[[5,8,10,5,6,[6,7],[6,7]]])
        closed[-1][1]["_gameloop"] = 9
        self.assertBoth(closed,[])

    def test_original_unit_coordinates_and_generation(self):
        snap = dict(m_tag=(120<<18)|1,m_snapshotUnitLink=75,m_targetUnitFlags=111,m_timer=0,
                    m_snapshotPoint=self.point)
        self.order["m_data"] = {"TargetUnit":snap}
        new = dict(snap,m_tag=(120<<22)|1,m_snapshotUnitLink=112)
        self.base[5]["m_data"] = {"TargetUnit":new}
        self.assertBoth(self.rows,[[5,None,8,5,6,[6,7],[6,7]]])
        self.assertEqual(source_point(self.order,self.base[5]),self.point)
        new["m_tag"] += 1
        with self.assertRaises(ValueError):
            source_point(self.order,self.base[5])


if __name__ == "__main__":
    unittest.main()
