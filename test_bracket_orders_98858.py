import struct
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from audit_bracket_orders_98858 import blocks, flat, verify
from bracket_orders_98858 import bracket


VALUE = dict(m_tag=5,m_snapshotUnitLink=12,m_snapshotPoint=dict(x=1,y=4,z=16))
CHANGED = dict(VALUE,m_snapshotPoint=dict(x=2,y=4,z=16))


def event(i,t,user,kind=27,value=VALUE):
    return i,t,user,kind,value


def rows(left=1,right=3):
    return [event(1,10,left),event(3,12,2),event(5,15,right)]


class BracketTests(unittest.TestCase):
    def test_strictly_distinct_users(self):
        for left,right in ((1,1),(2,3),(1,2)):
            self.assertIsNone(bracket(rows(left,right),12,2,VALUE))
        self.assertEqual(bracket(rows(),12,2,VALUE)[:4],(1,5,10,15))

    def test_endpoints_must_be_orders(self):
        for idx in (0,-1):
            events = rows()
            i,t,u,*_ = events[idx]
            events[idx] = event(i,t,u,105)
            self.assertIsNone(bracket(events,12,2,VALUE))

    def test_strict_loop_order(self):
        for tick in (10,15):
            self.assertIsNone(bracket(rows(),tick,2,VALUE))

    def test_conflicts_include_entire_boundary_ticks(self):
        for i,t in ((0,10),(2,11),(4,12),(6,15)):
            for k in (27,105):
                events = sorted(rows()+[event(i,t,5,k,CHANGED)])
                self.assertIsNone(bracket(events,12,2,VALUE))
                self.assertFalse(any(len(block)>=3 for block in blocks(events)))

    def test_snapshot_fields_and_disjoint_conflicts(self):
        for value in (dict(VALUE,m_snapshotUnitLink=99),dict(VALUE,m_timer=1)):
            self.assertIsNone(bracket(rows()+[event(4,13,1,105,value)],12,2,VALUE))
        events = [event(0,9,4,105,CHANGED),*rows(),event(6,16,5,27,CHANGED)]
        self.assertEqual(bracket(events,12,2,VALUE)[4],rows())

    def test_narrowest_valid_pair(self):
        events = [event(0,9,5),*rows(),event(6,17,5)]
        self.assertEqual(bracket(events,12,2,VALUE)[:4],(1,5,10,15))

    def test_four_height_corners(self):
        data = bytearray(80)
        struct.pack_into("<II",data,8,2,2)
        for i in range(4):
            struct.pack_into("<h",data,64+4*i,1)
        flat(data,VALUE["m_snapshotPoint"])
        data[76] = 2
        with self.assertRaises(ValueError):
            flat(data,VALUE["m_snapshotPoint"])

    def test_reject_byte_or_ordinal_change(self):
        with TemporaryDirectory() as tmp:
            branch = Path(tmp)
            (branch/"game-inputs.private.bin").write_bytes(b"abc")
            (branch/"ordinals.private.json").write_bytes(b"123")
            verify(b"abc",b"123",branch)
            for wire,index in ((b"abd",b"123"),(b"abc",b"124")):
                with self.assertRaises(ValueError):
                    verify(wire,index,branch)
