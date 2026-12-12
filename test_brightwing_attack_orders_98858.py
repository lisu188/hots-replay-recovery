import unittest
from copy import deepcopy

from brightwing_attack_orders_98858 import shape, translate


class BrightwingAttackOrders(unittest.TestCase):
    def setUp(self):
        self.src = dict(m_tag=(219<<18)|7,m_targetUnitFlags=111,m_timer=0,m_snapshotUnitLink=64,
                        m_snapshotControlPlayerId=2,m_snapshotUpkeepPlayerId=2,
                        m_snapshotPoint=dict(x=501111,y=205555,z=35309))
        self.new = dict(self.src,m_snapshotUnitLink=470,m_tag=(219<<22)|7)
        self.row = dict(_eventid=27,_gameloop=1858,m_cmdFlags=256,m_sequence=47,
                        m_abil=dict(m_abilLink=31,m_abilCmdIndex=0,m_abilCmdData=None),
                        m_unitGroup=None,m_otherUnit=None,m_data={"TargetUnit":self.src})

    def test_only_allowed_edits(self):
        before = deepcopy(self.row)
        output = translate(self.row,self.new)
        self.assertEqual(self.row,before)
        self.assertTrue(shape(output,26,470))
        self.assertEqual(output,dict(before,m_vector=None,m_abil=dict(before["m_abil"],m_abilLink=26),
                                     m_data={"TargetUnit":self.new}))

    def test_other_orders(self):
        for field,value in (("_eventid",105),("m_cmdFlags",257),("m_sequence",0),("m_sequence",True),
                            ("m_unitGroup",0),("m_otherUnit",1),("m_vector",{}),("m_data",{"TargetPoint":{}})):
            with self.subTest(field=field), self.assertRaises(ValueError):
                translate(dict(self.row,**{field:value}),self.new)
        for field,value in (("m_abilLink",26),("m_abilCmdIndex",1),("m_abilCmdData",0)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                translate(dict(self.row,m_abil=dict(self.row["m_abil"],**{field:value})),self.new)

    def test_wrong_source_shape(self):
        for field,value in (("m_snapshotUnitLink",470),("m_targetUnitFlags",175),("m_timer",1),
                            ("m_tag",219<<18),("m_tag",1024<<18|7)):
            source = dict(self.src,**{field:value})
            row = dict(self.row,m_data={"TargetUnit":source})
            with self.subTest(field=field), self.assertRaises(ValueError):
                translate(row,self.new)

    def test_corrupted_target(self):
        for field in ("m_snapshotControlPlayerId","m_snapshotUpkeepPlayerId","m_snapshotUnitLink",
                      "m_targetUnitFlags","m_timer","m_tag"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                translate(self.row,dict(self.new,**{field:self.new[field]+1}))
        for c in "xyz":
            new = deepcopy(self.new)
            new["m_snapshotPoint"][c] += 1
            with self.subTest(coordinate=c), self.assertRaises(ValueError):
                translate(self.row,new)
        with self.assertRaises(ValueError):
            translate(self.row,None)


if __name__ == "__main__":
    unittest.main()
