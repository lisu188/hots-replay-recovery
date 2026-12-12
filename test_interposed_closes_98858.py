"""Synthetic edge cases for exact triple selection and masked scoring."""
from unittest import TestCase, main

from interposed_closes_98858 import intervals, confirm
from interposed_controls_98858 import tally


def issue(key,explicit=False):
    return dict(_eventid=27,_gameloop=2*key,m_sequence=key,m_abil=(
        dict(m_abilLink=31,m_abilCmdIndex=0,m_abilCmdData=None) if explicit else None),
        m_cmdFlags=0x100 if explicit else 0x100108,m_data={"TargetPoint":{}},
        m_otherUnit=None,m_unitGroup=None)


def setup():
    rows=[issue(1),dict(_eventid=104,_gameloop=3,m_sequence=None),
          dict(_eventid=103,_gameloop=3,m_sequence=None,m_state=0),issue(2,True),issue(3)]
    parent={i:dict(rows[i],m_cmdFlags=0x80108,m_vector=None) for i in (0,4)}
    parent[1]=dict(rows[1],m_sequence=1)
    parent[3]=dict(rows[3],m_vector=None,m_abil=dict(rows[3]["m_abil"],m_abilLink=26))
    return rows,parent,{1:[0,1],2:[3],3:[4]}


def proposals(rows,parent,tracks):
    return list(intervals(list(enumerate(rows)),parent,tracks))


class TestTriples(TestCase):
    def test_exact(self):
        _,anchor,label=proposals(*setup())[0]
        self.assertEqual(anchor,[2,0,3,4,1,2,3,[1]])
        self.assertEqual(label,"100/TargetPoint/1/later")

    def test_missing_dependency(self):
        for i in (0,1,3,4):
            rows,parent,tracks=setup()
            del parent[i]
            self.assertFalse(proposals(rows,parent,tracks))

    def test_other_projected_reference(self):
        rows,parent,tracks=setup()
        tracks[1].append(6)
        self.assertFalse(proposals(rows,parent,tracks))

    def test_mismatch(self):
        rows,parent,tracks=setup()
        parent[1]["m_sequence"]=3
        with self.assertRaisesRegex(ValueError,"prefix"):
            proposals(rows,parent,tracks)

    def test_unmatched_suffix_or_reset(self):
        for extra in [issue(4,True),*({"_eventid":k} for k in (25,28,29,101,102))]:
            rows,parent,tracks=setup()
            rows.insert(4,extra)
            self.assertFalse(proposals(rows,parent,tracks))

    def test_repeated_key(self):
        for key in (1,2,3):
            rows,parent,tracks=setup()
            rows.append(issue(key))
            self.assertFalse(proposals(rows,parent,tracks))

    def test_active_or_gap_or_simultaneous(self):
        for field,value in (("m_cmdFlags",0x100100),("m_sequence",9),("_gameloop",3)):
            rows,parent,tracks=setup()
            rows[3][field]=value
            self.assertFalse(proposals(rows,parent,tracks))

    def test_masked_errors_scored(self):
        masked=[(2,27,1,True,None),(3,104,None,False,None),(3,103,None,False,0),
                (4,27,2,False,None),(6,27,3,True,None)]
        result=tally(masked,[1,7,9,2,3],lambda j,c:(256,"TargetPoint"))
        self.assertEqual(result["counts"],dict(windows=1,updates=1,wrong_update=1,wrong_close=1))
        with self.assertRaisesRegex(ValueError,"counterexample"):
            confirm(dict(summary={"98858":result}),{})


if __name__=="__main__":
    main()
