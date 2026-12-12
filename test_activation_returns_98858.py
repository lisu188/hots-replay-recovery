from collections import Counter, defaultdict
import unittest

from activation_returns_98858 import relation, score


P,Q = dict(x=0,y=0,z=3),dict(x=600,y=30,z=3)


def event(k,t,key=None,point=P,state=None):
    row = dict(_eventid=k,_gameloop=t,m_sequence=key,m_state=state)
    if k==27:
        row.update(m_cmdFlags=0x100108,m_abil=None,m_unitGroup=None,m_otherUnit=None,
                   m_data={"TargetPoint":point})
    elif k==104:
        row["m_target"] = point
    return row


def scan(*suffix):
    rows = [event(27,0,1),event(103,1,state=0),*suffix]
    for i,r in enumerate(rows):
        r["i"] = i
    stats = defaultdict(Counter)
    score(rows,41810,stats,{})
    return stats


class ReturnTests(unittest.TestCase):
    def test_return_after_another_order_and_first_occurrence(self):
        c = scan(event(103,2,2,state=2),event(27,3,3,Q),event(27,4,2),event(27,8,2,Q))
        self.assertEqual(c["bare_single"],{"PP_exact":1})
        self.assertEqual(c["bare_windows"]["more_returns"],1)

    def test_update_breaks_unupdated_window(self):
        for key in (None,2,3):
            c = scan(event(103,2,2,state=2),event(104,3,key,Q),event(27,4,3),event(27,5,2,Q))
            self.assertEqual(c["bare_all"],{"PP_above":1})
            self.assertNotIn("bare_unupdated",c)
            self.assertEqual("bare_next_keyless" in c,key is None)

    def test_manager_without_updates(self):
        c = scan(event(103,2,2,state=2),event(103,3,state=0),event(27,4,3),event(27,5,2,Q))
        self.assertEqual(c["bare_unupdated"],{"PP_above":1})
        self.assertNotIn("bare_single",c)

    def test_paired_target_versus_previous(self):
        for value,result in ((Q,"activation"),(P,"earlier"),(dict(P,x=7),"neither")):
            c = scan(event(104,2,2,Q),event(103,2,2,state=2),event(27,3,3),event(27,6,2,value))
            self.assertEqual(c["distinct_single"][result],1)
            self.assertNotIn("bare_windows",c)

    def test_recorded_positive_control(self):
        c = scan(event(27,2,2,Q),event(27,3,3),event(27,4,2,Q))
        self.assertEqual(c["recorded_single"],{"PP_exact":1})

    def test_same_loop_preserves_order(self):
        c = scan(event(104,2,2,Q),event(103,2,2,state=2),event(27,2,3),event(27,2,2,P))
        self.assertEqual(c["paired_single_delay_target"],{"0/PP_above":1})
        self.assertEqual(c["distinct_single"]["earlier"],1)

    def test_xyz_and_radius(self):
        for point,expected in ((P,"PP_exact"),(dict(P,z=6),"PP_zero"),
                               (dict(P,x=256),"PP_boundary"),(dict(P,x=257),"PP_above")):
            self.assertEqual(relation(P,point),expected)


if __name__=="__main__":
    unittest.main()
