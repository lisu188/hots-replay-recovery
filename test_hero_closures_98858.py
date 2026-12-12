from collections import Counter
import unittest

from audit_ordinary_closures_98858 import recover
from hero_closures_98858 import direct
from ordinary_closures_98858 import intervals


def row(k,t,key=None):
    return dict(_eventid=k,_gameloop=t,_userid={"m_userId":3},m_sequence=key)


class HeroClosureTests(unittest.TestCase):
    def setUp(self):
        unit = dict(m_tag=(3<<18)+2,m_snapshotUnitLink=55,m_snapshotPoint=dict(x=1,y=2,z=3))
        issue = dict(row(27,4,8),m_cmdFlags=0x100108,m_abil=None,m_unitGroup=None,
                     m_otherUnit=None,m_data={"TargetUnit":unit})
        self.items = [(1,issue),(3,dict(row(103,4),m_state=0)),(5,row(105,6,9)),
                      (6,dict(row(103,6,9),m_state=2))]
        snap = dict(unit,m_tag=(3<<22)+2,m_snapshotUnitLink=61)
        self.parent = {1:dict(issue,m_data={"TargetUnit":snap},m_cmdFlags=0x80108,m_vector=None)}

    def closures(self):
        tracks = {}
        for i,r in self.parent.items():
            tracks.setdefault(r["m_sequence"],[]).append(i)
        forward = [win[pos][0] for win,pos in intervals(self.items,self.parent,tracks,Counter())
                   if direct(win,pos,self.parent)]
        _,backward,_,_ = recover({3:self.items},self.parent)
        self.assertEqual(forward,[r[0] for r in backward])
        return forward

    def test_issue_and_close_can_share_a_loop(self):
        self.assertEqual(self.closures(),[3])
        self.items[1][1]["_gameloop"] = 5
        self.assertEqual(self.closures(),[3])
        self.items[1][1]["_gameloop"] = 6
        self.assertFalse(self.closures())

    def test_adjacent_physical_pair(self):
        self.items[2] = 4,self.items[2][1]
        self.assertFalse(self.closures())
        self.items[2] = 5,row(105,5,9)
        self.assertFalse(self.closures())

    def test_key_jump_foreign_pair_and_reuse(self):
        for a,b in ((11,11),(8,9),(10,9)):
            self.items[2][1]["m_sequence"] = a
            self.items[3][1]["m_sequence"] = b
            self.assertFalse(self.closures())
        self.items[2][1]["m_sequence"] = 9
        for key in (8,9):
            self.items.append((7,row(105,7,key)))
            self.assertFalse(self.closures())
            self.items.pop()

    def test_projected_close_or_other_use(self):
        for i in (3,5,6):
            self.parent[i] = row(103,5,8 if i == 3 else 9)
            self.assertFalse(self.closures())
            self.parent.pop(i)

    def test_missing_issue_and_reset(self):
        for k in (25,28,29,101,102):
            self.items.insert(1,(2,row(k,4)))
            self.assertFalse(self.closures())
            self.items.pop(1)
        self.parent.clear()
        self.assertFalse(self.closures())

    def test_preserve_exact_snapshot(self):
        snap = self.parent[1]["m_data"]["TargetUnit"]
        snap["m_snapshotPoint"] = dict(x=1,y=2,z=4)
        with self.assertRaisesRegex(ValueError,"Projected issuer"):
            self.closures()

    def test_direct_unit_boundary_only(self):
        self.assertFalse(direct(self.items,2,self.parent))
        self.items[2][1]["_eventid"] = 104
        self.assertFalse(direct(self.items,1,self.parent))
        self.items.pop(2)
        self.assertFalse(direct(self.items,1,self.parent))


if __name__ == "__main__":
    unittest.main()
