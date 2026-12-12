import unittest
from collections import Counter, defaultdict
from copy import deepcopy

from audit_held_ability_closes_98858 import reverse
from held_ability_closes_98858 import admitted, candidates, mapped_ability
from held_ability_controls_98858 import held, score


def event(kind,tick,key=None,**fields):
    return dict(_eventid=kind,_gameloop=tick,m_sequence=key,**fields)


def ability(tick,key,flags,link):
    return event(27,tick,key,m_cmdFlags=flags,m_abil=dict(m_abilLink=link,m_abilCmdIndex=0,m_abilCmdData=None),
                 m_data={"None":None},m_otherUnit=None,m_unitGroup=None)


class HeldCalibration(unittest.TestCase):
    def test_masked_error_is_counted(self):
        rows = [(1,103,None,None),(4,27,5,"tap"),(6,103,None,None),(7,27,6,None)]
        stats = defaultdict(Counter)
        score(rows,list(enumerate((None,5,4,6))),stats,{})
        self.assertEqual(stats["held_direct_1_bounded"],Counter(cases=1,wrong=1))
        score(rows,list(enumerate((None,5,None,6))),stats,{})
        self.assertEqual(stats["held_direct_1_bounded"]["absent"],1)

    def test_skipped_label_is_an_outcome(self):
        rows = [(1,103,None,None),(4,27,5,"tap"),(6,103,None,None),(7,27,7,None)]
        stats = defaultdict(Counter)
        score(rows,list(enumerate((6,5,5,7))),stats,{})
        self.assertEqual(stats["held_direct_2_bounded"],Counter(cases=1,skipped_in_use=1))

    def test_timing_and_mode_support(self):
        evidence = {"direct_1":{"recordings":{215:2,213:1}}}
        self.assertTrue(admitted("direct",1,215,(3,1,1),evidence))
        self.assertFalse(admitted("direct",1,213,(3,1,1),evidence))
        for timing in ((2,1,1),(3,0,1),(3,4,1),(3,1,0)):
            self.assertFalse(admitted("direct",1,215,timing,evidence))

    def test_exclude_changed_mount_flag(self):
        source = ability(4,5,0x100100,348)
        mapped = dict(ability(4,5,0x100,111),m_vector=None)
        self.assertIsNone(mapped_ability(source,mapped))
        self.assertFalse(held(mapped))
        self.assertTrue(held(dict(ability(4,5,0x80100,215),m_vector=None)))
        with self.assertRaises(ValueError):
            mapped_ability(ability(4,5,0x100100,493),mapped)


class HeldOrders(unittest.TestCase):
    def setUp(self):
        self.rows = [(1,event(103,1,m_state=0)),(2,ability(5,5,0x100100,493)),
                     (3,event(103,7,m_state=0)),(4,event(104,8,6)),(5,event(103,8,6,m_state=2))]
        self.base = {2:dict(ability(5,5,0x80100,215),m_vector=None)}
        self.evidence = {"direct_1":{"recordings":{215:6}},"direct_2":{"recordings":{215:3}},
                         "after_tap_1":{"recordings":{213:6,215:5}},"after_tap_2":{"recordings":{213:7,215:1}}}

    def both(self,rows,expected):
        result = [ids for _,_,ids,label,mode,timing in candidates(rows,self.base)
                  if admitted(label,ids[4]-ids[3],mode,timing,self.evidence)]
        self.assertEqual(result,expected)
        self.assertEqual([link for _,link in reverse(rows,self.base)],expected)

    def test_activation_and_skip(self):
        self.both(self.rows,[[2,3,5,5,6]])
        self.both(self.rows[:3]+self.rows[-1:],[[2,3,5,5,6]])
        skip = self.rows[:3]+[(4,ability(9,7,0x100,490))]
        self.both(skip,[[2,3,4,5,7]])
        for key in (5,6,7):
            self.both(skip+[(5,event(104,10,key))],[])
        self.both(self.rows[:3]+[(4,ability(9,8,0x100,490))],[])

    def test_projected_tap(self):
        tap = ability(2,4,256,490)
        rows = self.rows[:1]+[(9,tap)]+self.rows[1:]
        self.both(rows,[])
        self.base[9] = dict(tap,m_vector=None)
        self.both(rows,[[2,3,5,5,6]])
        self.base[9]["m_cmdFlags"] = 0x80100
        self.both(rows,[])

    def test_conflicts(self):
        for j,k,v in ((0,"_gameloop",3),(2,"_gameloop",5),(2,"m_sequence",5),(2,"m_state",1),
                      (2,"_gameloop",8),(3,"_gameloop",9),(4,"m_state",1),(4,"m_sequence",7)):
            changed = deepcopy(self.rows)
            changed[j][1][k] = v
            with self.subTest(field=k,row=j):
                self.both(changed,[])
        for inserted in (event(104,6),event(103,6,6,m_state=2),event(28,6),event(102,6)):
            self.both(self.rows[:2]+[(9,inserted)]+self.rows[2:],[])
        self.base[3] = event(103,7,5,m_state=0)
        self.both(self.rows,[])


if __name__ == "__main__":
    unittest.main()
