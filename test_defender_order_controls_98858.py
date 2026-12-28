from unittest import TestCase

from defender_order_controls_98858 import actors, qualifies


class UnitOrderControls(TestCase):
    def test_explicit_mode_includes_issuer_and_shape(self):
        a=dict(m_abilLink=387,m_abilCmdIndex=0,m_abilCmdData=None)
        r=dict(m_abil=a,m_cmdFlags=256,m_data={"TargetUnit":{}},m_vector=None,m_otherUnit=None,m_unitGroup=None)
        self.assertTrue(qualifies("Kaelthas",r))
        self.assertFalse(qualifies("Barbarian",r))
        self.assertTrue(qualifies("Greymane",dict(r,m_abil=dict(a,m_abilLink=26))))
        for bad in (dict(m_cmdFlags=0x80108),dict(m_abil=dict(a,m_abilCmdIndex=1)),dict(m_abil=None),
                    dict(m_vector=0),dict(m_abil=dict(a,m_abilCmdData=0)),dict(m_data={"TargetPoint":{}})):
            self.assertFalse(qualifies("Kaelthas",{**r,**bad}))

    def test_setup_follows_slot_not_user_and_stops_at_nonzero_loop(self):
        row=dict(_gameloop=0,_eventid=9,m_userId=1,m_slotId=0)
        slots=[dict(m_hero=b"Barbarian"),dict(m_hero=b"Greymane")]
        self.assertEqual(actors([row,dict(row,_gameloop=1,m_userId=2)],slots),{1:"Barbarian"})
        with self.assertRaises(ValueError):
            actors([row,row],slots)
