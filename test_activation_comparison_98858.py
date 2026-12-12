from collections import Counter, defaultdict
import unittest

from activation_comparison_98858 import compare, score


P = dict(x=0,y=0,z=2)
U = dict(m_tag=29,m_snapshotPoint=P,m_snapshotUnitLink=7)


def event(kind,tick,key=None,unit=U,state=None):
    row = dict(_eventid=kind,_gameloop=tick,m_sequence=key,m_state=state)
    if kind==27:
        row.update(m_cmdFlags=0x100108,m_abil=None,m_unitGroup=None,m_otherUnit=None,
                   m_data={"TargetUnit":unit})
    elif kind in (104,105):
        row["m_target"] = unit
    return row


def run_case(*suffix):
    rows = [event(27,0,1),event(103,1,state=0),*suffix]
    for i,r in enumerate(rows):
        r["i"] = i
    stats = defaultdict(Counter)
    score(rows,41810,stats,{})
    return stats


class ActivationTests(unittest.TestCase):
    def test_radius(self):
        for x,y,name in ((0,0,"zero"),(255,1,"below"),(256,0,"boundary"),(256,1,"above")):
            self.assertEqual(list(compare(P,dict(x=x,y=y,z=99))),["PP_"+name])

    def test_snapshot(self):
        self.assertEqual(list(compare(U,U)),["UU_exact"])
        self.assertEqual(next(compare(U,dict(U,m_snapshotPoint=dict(P,x=2)))),"UU_xyz")
        self.assertEqual(next(compare(U,dict(U,m_snapshotUnitLink=6))),"UU_other")
        self.assertEqual(next(compare(U,dict(U,m_tag=9))),"UU_switch")
        self.assertEqual(next(compare(dict(U,m_tag=0),dict(U,m_tag=0))),"UU_zero_exact")

    def test_keyless_segment(self):
        c = run_case(event(105,2,2),event(103,2,2,state=2),event(105,3),
                     event(104,4,unit=P),event(103,4,state=0))
        self.assertEqual(c["adjacent"]["UU_exact"],1)
        self.assertEqual(c["activation_first"]["UU_exact"],1)
        self.assertEqual(c["continuation"]["UP"],1)
        self.assertEqual(c["inside"]["rows"],2)
        self.assertNotIn("bare",c)

    def test_wrong_boundary(self):
        for stop in (event(103,3,7,state=0),event(28,3),event(103,3,state=1)):
            c = run_case(event(105,2,3),event(103,2,3,state=2),event(105,3),stop)
            self.assertEqual(c["jump"]["UU_exact"],1)
            self.assertNotIn("inside",c)
            self.assertNotIn("adjacent",c)

    def test_bare_is_barrier(self):
        c = run_case(event(103,2,2,state=2),event(103,3,state=0),
                     event(105,4,3),event(103,4,3,state=2))
        self.assertEqual(c["bare"],{"U":1,"U_immediate_close":1})
        self.assertNotIn("pair",c)

    def test_require_matching_key_and_loop(self):
        for manager in (event(103,2,4,state=2),event(103,3,2,state=2),event(103,2,2,state=1)):
            self.assertFalse(run_case(event(105,2,2),manager))


if __name__=="__main__":
    unittest.main()
