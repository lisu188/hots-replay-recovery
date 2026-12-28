from unittest import TestCase
from unittest.mock import patch

from mobile_target_controls_98858 import DEFENDERS, grounded, mode, unique


class MobileTargetControlTests(TestCase):
    def test_require_unique_inverse(self):
        knight,mage,giant=DEFENDERS
        self.assertEqual(unique({knight:{3},mage:{8},giant:{9}}),{knight:3,mage:8,giant:9})
        self.assertEqual(unique({knight:{3},mage:{3},giant:{7,9}}),{})
        self.assertEqual(unique({knight:{3},"Unrelated":{3}}),{})
        self.assertEqual(unique({knight:set()}),{})

    @patch("mobile_target_controls_98858.heights")
    def test_height_checks(self, probe):
        plane=type("Plane",(),dict(width=3,height=3))()
        xyz=dict(x=85,y=42,z=99)
        value={"m_snapshotPoint":xyz}
        for answers,expected in (((99,99,99,0),"exact"),((99,100,100,3),"fractional"),
                                 ((100,99,99,3),"different_height")):
            probe.return_value=answers
            self.assertEqual(grounded(plane,value),expected)
        probe.side_effect=ValueError("Unverified sign of terrain height")
        self.assertEqual(grounded(plane,value),"unverified_sign")
        probe.side_effect=ValueError("broken table")
        with self.assertRaisesRegex(ValueError,"broken"):
            grounded(plane,value)
        xyz["x"]=8192
        self.assertEqual(grounded(plane,value),"outside")

    def test_target_mode(self):
        r=dict(_eventid=27,m_cmdFlags=0x80108,m_abil=None,m_unitGroup=None,
               m_vector=None,m_otherUnit=None)
        self.assertEqual(mode(r),"implicit/524552")
        self.assertEqual(mode(dict(r,_eventid=105)),"update")
        a=dict(m_abilLink=26,m_abilCmdIndex=0,m_abilCmdData=None)
        self.assertEqual(mode(dict(r,m_cmdFlags=256,m_abil=a)),"ability/26/256")
        self.assertEqual(mode(dict(r,m_abil=dict(a,m_abilCmdData=0))),"other")
        self.assertEqual(mode(dict(r,m_abil=dict(a,m_abilCmdIndex=1))),"other")
        self.assertEqual(mode(dict(r,m_unitGroup=0)),"other")
