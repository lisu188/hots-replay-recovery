import unittest
from copy import deepcopy

from audit_bounded_aim_98858 import clean_prefix, intervals, verify_actor


def event(kind,t,key=None,**fields):
    return dict(_eventid=kind,_gameloop=t,m_sequence=key,**fields)


class BoundedAimAudit(unittest.TestCase):
    def setUp(self):
        order = event(27,11,101,m_abil=None,m_cmdFlags=0x100108,m_data={"TargetPoint":{}})
        self.rows = [(1,event(103,8,m_state=0)),(2,order),(3,event(104,11)),(4,event(104,13)),
                     (5,event(103,13,m_state=0)),(6,event(27,13,102,m_abil={},m_cmdFlags=256))]
        self.parent = {2:dict(order,m_vector=None,m_cmdFlags=0x80108)}

    def test_same_loop_order(self):
        _,link,trigger = next(intervals(self.rows,self.parent))
        self.assertEqual(link,[2,5,6,101,102,[3,4],[3,4]])
        self.assertEqual(trigger,"order")
        for field,value in (("m_sequence",101),("_gameloop",12),("m_sequence",103)):
            changed = deepcopy(self.rows)
            changed[-1][1][field] = value
            self.assertFalse(list(intervals(changed,self.parent)))

    def test_activation_forms(self):
        marker = event(103,13,102,m_state=2)
        base = self.rows[:-1]
        self.assertEqual(next(intervals(base+[(6,marker)],self.parent))[2],"activation")
        for k in (104,105):
            rows = base+[(6,event(k,13,102)),(7,marker)]
            self.assertEqual(next(intervals(rows,self.parent))[2],"pair")
            for n,t,q in ((9,13,102),(7,14,102),(7,13,103)):
                altered = rows[:-1]+[(n,event(103,t,q,m_state=2))]
                self.assertFalse(list(intervals(altered,self.parent)))

    def test_earlier_segment(self):
        close = self.rows[:1]
        explicit = [(2,event(27,9,38,m_abil={"m_abilLink":31},m_cmdFlags=256))]
        pair = [(7,event(105,10,39)),(8,event(103,10,39,m_state=1))]
        self.assertTrue(clean_prefix(close,1))
        self.assertTrue(clean_prefix(close+explicit+pair,4))
        self.assertTrue(clean_prefix(close+explicit,2))
        for bad in (pair,explicit+pair,close+pair,close+explicit+pair[1:],
                    close+explicit+[(6,pair[0][1]),pair[1]],close+explicit+self.rows[2:3],
                    close+[(2,event(27,9,38,m_abil=None,m_cmdFlags=0x100108))],close+[(3,event(28,9))]):
            self.assertFalse(clean_prefix(bad,len(bad)))

    def test_conflicts(self):
        for pos,field,value in ((0,"_gameloop",9),(0,"m_state",1),(1,"m_cmdFlags",0x110108),
                                (2,"m_sequence",101),(3,"_eventid",105),(4,"m_sequence",102)):
            changed = deepcopy(self.rows)
            changed[pos][1][field] = value
            self.assertFalse(list(intervals(changed,self.parent)))
        for extra in (101,102):
            self.assertFalse(list(intervals(self.rows+[(7,event(104,14,extra))],self.parent)))
        self.assertFalse(list(intervals([(0,event(103,4,103,m_state=2))]+self.rows,self.parent)))
        for i in (3,4,5):
            self.assertFalse(list(intervals(self.rows,{**self.parent,i:event(104,11,101)})))

    def test_actor_conflict(self):
        class Owners:
            def lookup(self,*_):
                return (2,2),"alive"

        tag = (71,1)
        delta = dict(m_removeMask={"None":None},m_addUnitTags=[(71<<18)|1])
        rows = [(0,event(28,3,m_controlGroupId=10,m_delta=delta)),*self.rows]
        states = {tag:[(1,"HeroGreymane",2,True)]}
        primary = {tag:(2,b"HeroGreymane",[])}
        def actor(conflicts):
            return verify_actor(rows,2,states,primary,Owners(),conflicts)(2,11,13)
        self.assertEqual(actor({}),"HeroGreymane")
        for lo,hi in ((10,11),(12,12),(13,14)):
            with self.assertRaises(ValueError):
                actor({tag:[(lo,hi)]})
        states[tag].append((12,"HeroGreymane",2,False))
        with self.assertRaises(ValueError):
            actor({})
        states[tag] = [(1,"VehicleDragon",2,True)]
        primary.clear()
        self.assertIsNone(actor({}))


if __name__ == "__main__":
    unittest.main()
