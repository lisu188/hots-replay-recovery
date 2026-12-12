from collections import Counter
import unittest

from ordinary_closures_98858 import intervals


def row(kind, seq, tick, state=None):
    e=dict(_eventid=kind,m_sequence=seq,_gameloop=tick,_userid={"m_userId":3})
    if kind==27:
        e.update(m_cmdFlags=0x100108,m_abil=None,m_unitGroup=None,m_otherUnit=None,m_data={"TargetPoint":{}})
    if kind==103:
        e["m_state"]=state
    return e


class PriorCloseTests(unittest.TestCase):
    def setUp(self):
        self.items=[(1,row(27,10,5)),(2,row(104,None,6)),(3,row(103,None,7,0)),
                    (4,row(105,11,8)),(5,row(103,11,8,2))]
        self.parent={1:dict(self.items[0][1],m_cmdFlags=0x80108),2:row(104,10,6)}
        self.tracks={10:[1,2]}

    def run_case(self):
        return list(intervals(self.items,self.parent,self.tracks,Counter()))

    def test_keyed_boundary_and_bare_boundary(self):
        self.assertEqual(self.run_case(),[(self.items,2)])
        self.items.pop(3)
        self.assertEqual(self.run_case(),[(self.items,2)])

    def test_direct_and_interruption(self):
        self.items.pop(1)
        self.tracks[10]=[1]
        self.assertEqual(self.run_case(),[(self.items,1)])
        for k in (25,28,29,101,102):
            self.items.insert(1,(2,row(k,None,6)))
            self.assertFalse(self.run_case())
            self.items.pop(1)

    def test_nonconsecutive_and_reused_keys(self):
        for key in (9,10,11,12):
            self.items.insert(0,(0,row(27,key,3)))
            self.assertEqual(bool(self.run_case()),key==9)
            self.items.pop(0)
        self.items[3][1]["m_sequence"]=self.items[4][1]["m_sequence"]=12
        self.assertFalse(self.run_case())

    def test_foreign_update_or_gap(self):
        self.items[1][1]["m_sequence"]=9
        self.assertFalse(self.run_case())
        self.items[1][1]["m_sequence"]=None
        self.parent.pop(2)
        self.assertFalse(self.run_case())

    def test_conflicting_track(self):
        for key in (10,11):
            self.tracks.setdefault(key,[]).append(9)
            self.assertFalse(self.run_case())
            self.tracks[key].pop()

    def test_c0_and_c2_cannot_share_loop(self):
        self.items[2][1]["_gameloop"]=8
        self.assertFalse(self.run_case())

    def test_paired_event_must_be_contiguous(self):
        self.items[4]=(6,self.items[4][1])
        self.assertFalse(self.run_case())

    def test_exclude_prior_close_and_ability(self):
        self.parent[3]=row(103,10,7,0)
        self.assertFalse(self.run_case())
        self.parent.pop(3)
        self.items[0][1]["m_abil"]={"m_abilLink":31}
        self.assertFalse(self.run_case())


if __name__=="__main__":
    unittest.main()
