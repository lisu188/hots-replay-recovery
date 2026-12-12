import unittest

from hero_snapshot_orders_98858 import living, mapped, selected_orders, unchanged_position


def selection(tag,mask=None):
    return {"_eventid":28, "_userid":{"m_userId":3}, "m_controlGroupId":10,
            "m_delta":{"m_addUnitTags":[tag],"m_removeMask":mask or {"None":None}}}


class TestHeroSnapshotOrders(unittest.TestCase):
    def test_initial_and_reset(self):
        issue={"_eventid":27}
        h=selection((9<<18)|1)
        trace=[h,issue,{"_eventid":101},h,issue,selection((10<<18)|2,{"ZeroIndices":[]}),issue]
        self.assertEqual([(i,tag,n) for i,_,tag,n in selected_orders(enumerate(trace))],
                         [(1,(9,1),0),(4,None,3),(6,(10,2),5)])

    def test_distinct_actors(self):
        trace=[selection(12),selection(13),{"_eventid":27}]
        self.assertIsNone(next(selected_orders(enumerate(trace)))[2])

    def test_packed_generation(self):
        r=selection((9<<22)|7)
        self.assertTrue(mapped((9,7),r,3))
        self.assertFalse(mapped((9,8),r,3))
        self.assertFalse(mapped((9,7),r,4))
        self.assertFalse(mapped((9,7),selection((9<<18)|7),3))

    def test_life_gate(self):
        tag=(9,1)
        life=[(5,True),(19,False)]
        owners={tag:[(5,"HeroGreymane",2,True)]}
        units={tag:("HeroGreymane",(2,2),life,life)}
        self.assertTrue(living(tag,2,6,owners,units,{}))
        self.assertFalse(living(tag,2,5,owners,units,{}))
        self.assertFalse(living(tag,3,7,owners,units,{}))
        self.assertFalse(living(tag,2,19,owners,units,{}))
        for t in (6,7,8):
            self.assertFalse(living(tag,2,t,owners,units,{tag:[(6,8)]}))

    def test_distinct_revive_time(self):
        tag=(9,1)
        life=[(5,True)]
        owners={tag:[(5,"HeroGreymane",2,True)]}
        units={tag:("HeroGreymane",(2,2),life,[(6,True)])}
        self.assertFalse(living(tag,2,8,owners,units,{}))

    def test_position_requires_consensus(self):
        p={"m_snapshotPoint":dict(x=10,y=20,z=-5)}
        self.assertTrue(unchanged_position({3:{(10,20,-5)}},p))
        self.assertFalse(unchanged_position({},p))
        self.assertFalse(unchanged_position({3:{(10,20,-5),(10,20,-4)}},p))
        self.assertFalse(unchanged_position({3:{(10,20,-5)},4:{(9,20,-5)}},p))
