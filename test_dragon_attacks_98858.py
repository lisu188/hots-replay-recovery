"""Limits of the activation, owner and command filters."""
import unittest
from dragon_attacks_98858 import active, mode, vehicle_snapshot, DRAGON
from dragon_vehicle_cycles import Cycle


FIRST=Cycle(1,0,3362,2514,8,2,(57,1),19680)
TRACK={FIRST.tag:[(0,DRAGON,0,True),(2278,DRAGON,12,True),
                  (2514,DRAGON,8,True),(3362,DRAGON,8,False)]}


def snapshot(bits):
    return dict(m_targetUnitFlags=111,m_timer=0,m_snapshotUnitLink=67 if bits==18 else 29,
                m_snapshotControlPlayerId=8,m_snapshotUpkeepPlayerId=8 if bits==18 else 12,
                m_tag=(57<<bits)|1)


class TestDragon(unittest.TestCase):
    def test_strict_bounds(self):
        for t in (0,2279,2514,2515,3361,3362,3363):
            self.assertEqual(active(FIRST,t,TRACK),2514<t<3362)

    def test_transfer(self):
        history={FIRST.tag:[*TRACK[FIRST.tag][:3],(2700,DRAGON,12,True)]}
        self.assertFalse(active(FIRST,2700,history))
        self.assertFalse(active(FIRST,2800,history))

    def test_owner_convention(self):
        for bits in (18,22):
            s=snapshot(bits)
            self.assertTrue(vehicle_snapshot(s,FIRST,bits))
            for k in ("m_snapshotControlPlayerId","m_snapshotUpkeepPlayerId"):
                self.assertFalse(vehicle_snapshot(dict(s,**{k:s[k]+1}),FIRST,bits))

    def test_pilot_upkeep_does_not_transfer(self):
        old=snapshot(18)
        new=snapshot(22)
        self.assertFalse(vehicle_snapshot(dict(new,m_snapshotUpkeepPlayerId=old["m_snapshotUpkeepPlayerId"]),FIRST,22))

    def test_generation(self):
        for bits in (18,22):
            for word in ((57<<bits)|2,(52<<bits)|1):
                self.assertFalse(vehicle_snapshot(dict(snapshot(bits),m_tag=word),FIRST,bits))

    def test_type_flags(self):
        s=snapshot(22)
        for k in ("m_snapshotUnitLink","m_timer","m_targetUnitFlags"):
            self.assertFalse(vehicle_snapshot(dict(s,**{k:s[k]+1}),FIRST,22))

    def test_implicit(self):
        row=dict(m_abil=None,m_cmdFlags=0x100108,m_sequence=1)
        self.assertTrue(mode(row,None,0x100108))
        self.assertFalse(mode(row,None,0x80108))
        self.assertFalse(mode(row,198,0x100108))

    def test_explicit(self):
        row=dict(m_abil=dict(m_abilLink=198,m_abilCmdIndex=0,m_abilCmdData=None),m_cmdFlags=256,m_sequence=2)
        self.assertTrue(mode(row,198,256))
        for k,v in (("m_vector",{}),("m_otherUnit",1),("m_unitGroup",1),("m_sequence",0)):
            self.assertFalse(mode(dict(row,**{k:v}),198,256))


if __name__=="__main__":
    unittest.main()
