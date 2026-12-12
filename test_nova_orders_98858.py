import unittest
from copy import deepcopy

from nova_orders_98858 import MODES, command, convert


class NovaOrders(unittest.TestCase):
    def setUp(self):
        self.src = dict(m_targetUnitFlags=111,m_timer=0,m_tag=(184<<18)|1,m_snapshotUnitLink=75,
                        m_snapshotControlPlayerId=2,m_snapshotUpkeepPlayerId=2,
                        m_snapshotPoint=dict(x=250100,y=301004,z=32768))
        self.new = dict(self.src,m_tag=(184<<22)|1,m_snapshotUnitLink=112)

    def order(self,n,flags):
        ability = None if n is None else dict(m_abilLink=n,m_abilCmdIndex=0,m_abilCmdData=None)
        return dict(_eventid=27,m_unitGroup=None,m_otherUnit=None,m_abil=ability,m_sequence=42,
                    m_data={"TargetUnit":self.src},m_cmdFlags=flags)

    def test_exact_conversions(self):
        for n,f,new,g in [(None,1048840,None,524552),(31,256,26,256),(261,2097408,261,1048832),
                          (572,2097408,387,1048832),(125,256,269,256)]:
            row = self.order(n,f)
            output = convert(row,self.new,MODES[n,f])
            self.assertEqual(output,dict(self.order(new,g),m_vector=None,m_data={"TargetUnit":self.new}))
            self.assertEqual(row,self.order(n,f))

    def test_other_modes(self):
        for n,f in [(115,256),(365,256),(555,256),(261,256),(31,2097408),(None,256),(551,256)]:
            self.assertNotIn(command(self.order(n,f)),MODES)
        with self.assertRaises(ValueError):
            convert(self.order(261,2097408),self.new,MODES[572,2097408])

    def test_order_shape(self):
        row = self.order(125,256)
        for key,value in (("m_sequence",0),("m_sequence",True),("m_unitGroup",1),("m_otherUnit",1),
                          ("m_vector",{}),("m_data",{"TargetPoint":{}}),("_eventid",105)):
            self.assertIsNone(command(dict(row,**{key:value})))
        for key,value in (("m_abilCmdIndex",4),("m_abilCmdData",1)):
            self.assertIsNone(command(dict(row,m_abil=dict(row["m_abil"],**{key:value}))))

    def test_bad_snapshot(self):
        row = self.order(31,256)
        for key in ("m_snapshotControlPlayerId","m_snapshotUpkeepPlayerId","m_targetUnitFlags",
                    "m_snapshotUnitLink","m_timer","m_tag"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                convert(row,dict(self.new,**{key:self.new[key]+1}),MODES[31,256])
        for c in "xyz":
            changed = deepcopy(self.new)
            changed["m_snapshotPoint"][c] += 1
            with self.subTest(coordinate=c), self.assertRaises(ValueError):
                convert(row,changed,MODES[31,256])


if __name__ == "__main__":
    unittest.main()
