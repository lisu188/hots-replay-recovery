"""Synthetic tests for physical key, pilot and target-mode gates."""
from unittest import TestCase,main

from slam_altitude_98858 import fresh,pilot,projected_modes
from audit_slam_altitude_98858 import primary,witnesses


def history(keys):
    return [(i,dict(_eventid=k,m_sequence=v)) for i,(k,v) in enumerate(keys)]


class TestSlamAltitude(TestCase):
    def test_explicit_gap(self):
        self.assertEqual(list(fresh(history([(103,488),(104,None),(27,489),(27,494)]))),[2,3])

    def test_repeated_key(self):
        for kind in (27,103,104,105):
            self.assertFalse(list(fresh(history([(27,11),(kind,11)]))))

    def test_older_key(self):
        self.assertFalse(list(fresh(history([(105,18),(27,17)]))))

    def test_pilot(self):
        tag=(57,1)
        states={tag:[(12,"VehicleDragon",8,True),(42,"VehicleDragon",8,False)]}
        active={tag:(12,8)}
        self.assertTrue(pilot(tag,8,13,states,active))
        for t in (11,12,42,45):
            self.assertFalse(pilot(tag,8,t,states,active))
        self.assertFalse(pilot(tag,7,13,states,active))
        self.assertFalse(pilot(tag,8,13,states,{}))
        self.assertFalse(pilot((57,2),8,13,states,active))

    def test_primary_command(self):
        ability=dict(m_abilCmdIndex=0,m_abilCmdData=None,m_abilLink=261)
        self.assertTrue(primary(dict(m_abil=ability)))
        self.assertFalse(primary(dict(m_abil=ability,m_vector={})))
        self.assertFalse(primary(dict(m_abil=dict(ability,m_abilCmdIndex=1))))

    def test_mode_mapping(self):
        r=dict(_eventid=27,m_data={"TargetUnit":{}},m_abil={"m_abilLink":274},m_sequence=7,
               m_cmdFlags=256,_gameloop=50,_userid={"m_userId":3})
        dst=dict(r,m_abil={"m_abilLink":89})
        self.assertEqual(projected_modes([(2,r)],{2:dst}),{(274,256,256):1})
        with self.assertRaisesRegex(ValueError,"parent ability"):
            projected_modes([(2,r)],{2:dict(dst,m_sequence=8)})

    def test_alias(self):
        from collections import Counter
        aliases=Counter({("HeroFaerieDragon",470):2,("HeroTyrande",470):1})
        with self.assertRaisesRegex(ValueError,"Shared current type"):
            witnesses([(Counter(),aliases,Counter())])


if __name__=="__main__":
    main()
