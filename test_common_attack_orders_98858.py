"""Synthetic checks of the target eligibility boundary without replay files."""
from collections import Counter
import struct
import unittest
from unittest.mock import Mock

from audit_common_attack_orders_98858 import height
from common_attack_orders_98858 import OWNER_FIELDS, resolve


def fixture():
    tag,actor,pair=(7,3),"TownFixture",(11,11)
    point=(13000,21800,31888)
    snap=dict(m_targetUnitFlags=111,m_timer=0,m_tag=(7<<18)|3,m_snapshotUnitLink=701,
              m_snapshotPoint=dict(zip("xyz",point)),**dict(zip(OWNER_FIELDS,pair)))
    row={"_userid":{"m_userId":4},"_gameloop":120,"m_data":{"TargetUnit":snap}}
    guard=Mock()
    guard.lookup.return_value=(pair,"alive")
    geo=(guard,{},{actor:{701}},{701:{actor}},{},{tag:(actor,point,pair)},{tag:121},{},200,None)
    return row,(tag,actor,pair),geo,Counter({(actor,300):2}),Counter(),Counter()


class TargetChecks(unittest.TestCase):
    def test_exact_generation(self):
        target=resolve(*fixture())
        self.assertEqual(target["m_tag"],(7<<22)|3)
        self.assertEqual(target["m_snapshotUnitLink"],300)

    def test_lifetime_edge_and_owner(self):
        row,obj,geo,witness,good,bad=fixture()
        row["_gameloop"]=121
        self.assertIsNone(resolve(row,obj,geo,witness,good,bad))
        row["_gameloop"]=120
        geo[0].lookup.return_value=((12,12),"alive")
        self.assertIsNone(resolve(row,obj,geo,witness,good,bad))

    def test_ambiguous_source_and_target_labels(self):
        for failure in ("old","current","alias"):
            args=fixture()
            if failure=="old":
                args[2][3][701].add("Other")
            elif failure=="current":
                args[3][args[1][1],301]+=1
            else:
                args[3]["Other",300]+=1
            self.assertIsNone(resolve(*args))

    def test_coordinates(self):
        args=fixture()
        args[0]["m_data"]["TargetUnit"]["m_snapshotPoint"]["x"]+=1
        self.assertIsNone(resolve(*args))
        grid=bytearray(80)
        struct.pack_into("<II",grid,8,2,2)
        struct.pack_into("<HxxHxxHxxH",grid,64,100,103,101,110)
        self.assertTrue(height(grid,(50,2048,1608)))
        self.assertFalse(height(grid,(50,2048,1609)))


if __name__=="__main__":
    unittest.main()
