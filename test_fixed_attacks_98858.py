"""Checks for strict pre-transition tower, gate and wall orders."""
from collections import defaultdict
import unittest

from audit_fixed_attacks_98858 import snapshot
from fixed_attacks_98858 import exact,placement,TOWER


TAG=(12,1)
XYZ=(4096,8192,400)
OBJ=(TAG,TOWER,(12,12))


def order():
    return dict(m_abil=dict(m_abilLink=572,m_abilCmdIndex=0,m_abilCmdData=None),m_cmdFlags=256,
                m_data={"TargetUnit":{}},m_sequence=5)


def unit():
    return dict(m_tag=(12<<18)|1,m_snapshotUnitLink=531,m_targetUnitFlags=111,m_timer=0,
                m_snapshotControlPlayerId=12,m_snapshotUpkeepPlayerId=12,m_snapshotPoint=dict(zip("xyz",XYZ)))


def transitions():
    h=defaultdict(list)
    h[12]=[dict(_eventid=1,_gameloop=0,m_unitTagRecycle=1,m_unitTypeName=TOWER.encode(),
               m_controlPlayerId=12,m_upkeepPlayerId=12,m_x=1,m_y=2),
           dict(_eventid=4,_gameloop=101,m_unitTypeName=b"TownCannonTowerDead"),
           dict(_eventid=2,_gameloop=130)]
    return h


class Tests(unittest.TestCase):
    def ok(self,s,when=100):
        return placement(s,TOWER,OBJ,{TAG:(XYZ,TOWER)},{TAG:101},when)

    def test_strict_transition(self):
        for t in (100,101,110,130):
            self.assertEqual(self.ok(unit(),t),t==100)
            self.assertEqual(snapshot(None,None,transitions(),unit(),t,18),(TOWER,12) if t==100 else None)

    def test_old_generation(self):
        self.assertIsNone(snapshot(None,None,transitions(),dict(unit(),m_tag=(12<<18)|2),100,18))

    def test_transfer(self):
        h=transitions()
        h[12].insert(1,dict(_eventid=3,_gameloop=50))
        self.assertIsNone(snapshot(None,None,h,unit(),100,18))

    def test_xyz(self):
        for k in "xyz":
            s=unit()
            s["m_snapshotPoint"][k]+=1
            self.assertFalse(self.ok(s))

    def test_owner_flags(self):
        for name in ("m_snapshotControlPlayerId","m_snapshotUpkeepPlayerId","m_targetUnitFlags","m_timer"):
            s=unit()
            s[name]+=1
            self.assertFalse(self.ok(s))
            self.assertIsNone(snapshot(None,None,transitions(),s,100,18))

    def test_link_and_flags(self):
        self.assertTrue(exact(order(),572,256))
        self.assertFalse(exact(order(),31,256))
        self.assertFalse(exact(order(),572,1048832))

    def test_shape(self):
        for k,v in (("m_sequence",0),("m_vector",{}),("m_otherUnit",1),("m_unitGroup",1),("m_data",{"None":None})):
            self.assertFalse(exact(dict(order(),**{k:v}),572,256))

    def test_primary(self):
        for name in ("m_abilCmdIndex","m_abilCmdData"):
            r=order()
            r["m_abil"][name]=1
            self.assertFalse(exact(r,572,256))


if __name__=="__main__":
    unittest.main()
