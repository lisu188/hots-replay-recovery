import unittest
from collections import Counter, defaultdict

from bounded_aim_98858 import clear_history, runs
from clear_aim_controls_98858 import score, tap


def issue(key=12,loop=9):
    return dict(_eventid=27,m_sequence=key,_gameloop=loop,m_cmdFlags=0x100108,
                m_abil=None,m_unitGroup=None,m_otherUnit=None,m_data={"TargetPoint":{"x":2000,"y":5000,"z":1}})


def mark(state,key,t):
    return dict(_eventid=103,m_state=state,m_sequence=key,_gameloop=t)


def point(key,t):
    return dict(_eventid=104,m_sequence=key,_gameloop=t,m_target={"x":1200,"y":5000,"z":1})


class AimChecks(unittest.TestCase):
    def setUp(self):
        self.items=list(enumerate([mark(0,None,6),issue(),point(None,10),mark(0,None,10),
                                   point(13,10),mark(2,13,10)]))
        self.parent={1:dict(issue(),m_cmdFlags=0x80108,m_vector=None)}

    def find(self):
        return list(runs(self.items,self.parent,{12:[1]}))

    def test_same_loop_prefix(self):
        self.assertEqual(self.find()[0][1],[1,3,5,12,13,[2],[2]])
        self.items[5]=(6,self.items[5][1])
        self.assertEqual(self.find(),[])

    def test_no_synthetic_command(self):
        self.items[4:]=[(4,mark(2,13,11))]
        self.assertEqual(self.find()[0][1][2],4)
        self.items[4:]=[(4,mark(1,13,11))]
        self.assertFalse(self.find())

    def test_right_issue_or_reuse(self):
        self.items[4:]=[(4,issue(13,11))]
        self.assertEqual(len(self.find()),1)
        self.items.append((5,issue(13,12)))
        self.assertFalse(self.find())

    def test_short_gap_and_existing_keys(self):
        self.items[0][1]["_gameloop"]=7
        self.assertFalse(self.find())
        self.items[0][1]["_gameloop"]=6
        self.items[2][1]["m_sequence"]=99
        self.assertFalse(self.find())

    def test_older_hold_cannot_be_ignored(self):
        fast=dict(issue(11,6),m_abil={"m_abilLink":31},m_cmdFlags=0x200100)
        older=dict(issue(10,4),m_abil={"m_abilLink":5},m_cmdFlags=0x100100)
        prefix=[(0,mark(0,None,3)),(1,older),(2,fast)]
        self.assertFalse(clear_history(prefix,3))
        older["m_cmdFlags"]=0x100
        self.assertTrue(clear_history(prefix,3))
        prefix.extend([(3,point(12,7)),(4,mark(1,12,7))])
        self.assertTrue(clear_history(prefix,5))
        prefix[-1][1]["m_sequence"]=13
        self.assertFalse(clear_history(prefix,5))

    def test_control_earlier_hold_2166(self):
        masked=[(7801,103,None,None),(7804,27,2166,None),(7805,27,2167,"tap"),
                (7808,27,2168,"P"),(7809,104,None,None),(7809,103,None,None),(7810,27,2169,"tap")]
        truth=list(enumerate([2164,2166,2167,2168,2168,2166,2169]))
        stats=defaultdict(Counter)
        score(masked,truth,stats,{})
        self.assertEqual(stats["held_27_3_1_other"]["wrong_close"],1)
        self.assertEqual(len(stats),1)
        self.assertFalse(tap(dict(m_abil={},m_cmdFlags=0x80100)))
        self.assertTrue(tap(dict(m_abil={},m_cmdFlags=0x100100)))

    def test_scores_hidden_until_after_selection(self):
        masked=[(7,103,None,None),(10,27,11,"P"),(11,104,None,None),
                (11,103,None,None),(11,27,12,None)]
        for actual in [7,11]:
            stats=defaultdict(Counter)
            score(masked,list(enumerate([9,11,actual,actual,12])),stats,{})
            counts=stats["clear_103_3_0_other"]
            self.assertEqual((counts["windows"],counts["points"]),(1,1))
            self.assertEqual(counts["wrong_point"]+counts["wrong_close"],2*(actual!=11))


if __name__=="__main__":
    unittest.main()
