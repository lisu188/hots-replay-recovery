"""Small offline negative checks. No recordings are required."""
from copy import deepcopy
import struct
import unittest

from audit_fractional_unit_orders_98858 import on_slope
from fractional_spell_orders_98858 import existing


def sample():
    tag = (4,3)
    snap = dict(m_tag=(4<<18)|3,m_snapshotUnitLink=7,m_snapshotPoint={"x":41,"y":42,"z":43})
    row = dict(_eventid=27,_gameloop=36,_userid={"m_userId":4},m_abil={"m_abilLink":572},
               m_cmdFlags=2097408,m_sequence=9,m_data={"TargetUnit":snap})
    target = dict(snap,m_tag=(4<<22)|3,m_snapshotUnitLink=17)
    new = dict(row,m_abil={"m_abilLink":387},m_cmdFlags=1048832,m_data={"TargetUnit":target},m_vector=None)
    return [(1,row,tag,"example",(2,2)),(2,deepcopy(row),tag,"example",(2,2))],{1:new,2:deepcopy(new)}


class CheckEvidence(unittest.TestCase):
    def test_existing(self):
        rows,prior=sample()
        modes,labels=existing(rows,prior)
        self.assertEqual(modes,{(572,2097408):{(387,1048832)}})
        self.assertEqual(labels,{("example",7):{17}})

    def test_existing_conflict(self):
        for field in ("m_abilLink","m_cmdFlags","m_snapshotUnitLink","m_tag","m_sequence","m_vector"):
            with self.subTest(field=field):
                rows,prior=sample()
                modified=prior[2]
                if field=="m_abilLink":
                    modified=modified["m_abil"]
                if field in ("m_snapshotUnitLink","m_tag"):
                    modified=modified["m_data"]["TargetUnit"]
                modified[field]=1
                with self.assertRaises(ValueError):
                    existing(rows,prior)

    def test_fractional_grid(self):
        grid=bytearray(80)
        struct.pack_into("<II",grid,8,2,2)
        struct.pack_into("<HxxHxxHxxH",grid,64,100,103,101,110)
        # A single final truncation yields 1609. Truncating X first yields 1608.
        self.assertTrue(on_slope(grid,(50,2048,1608)))
        self.assertFalse(on_slope(grid,(50,2048,1609)))
        self.assertFalse(on_slope(grid,(0,0,1600)))
        self.assertFalse(on_slope(grid,(4096,0,0)))


if __name__=="__main__":
    unittest.main()
