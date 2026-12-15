from itertools import product
from unittest import TestCase

from ordinary_target_delivery_98858 import FLAGS, TEXT_RVA, relative, route, supplied_or_next


class DeliveryTests(TestCase):
    def setUp(self):
        self.target = dict(m_targetUnitFlags=111,m_tag=0x5c00001,
                           m_snapshotPoint=dict(x=100,y=2,z=3))
        self.held = dict(self.target,m_snapshotPoint=dict(x=7,y=2,z=3))

    def test_equal_assignment_and_later_delivery(self):
        for active,ident,lookup,count in product((False,True),(0,1),(0,15,16,255),range(33)):
            r = route(self.held,self.target,active=active,last_id=ident,lookup=lookup,count=count)
            self.assertFalse(r["assignment_changed"])
            self.assertTrue(r["side_lookup"])
            first = active and ident==0
            repeat = active and ident!=0 and lookup!=16
            self.assertEqual(r["dispatch"],"first" if first else "repeat" if repeat else None)
            self.assertEqual(r["filter_slots"],0 if first or lookup==16 else count)
            self.assertEqual(r["routed_slots"],count if first or repeat else 0)
            self.assertEqual(r["selection_read"],first or lookup!=16)
            self.assertIsNone(r["object_acceptance"])
        self.assertEqual(self.held["m_snapshotPoint"]["x"],7)
        self.assertEqual(self.target["m_snapshotPoint"]["x"],100)

    def test_invalid_or_different(self):
        state = dict(active=True,last_id=0,lookup=1,count=1)
        for override in (dict(m_tag=0),dict(m_tag=0xffffffff),dict(m_tag=1),dict(m_targetUnitFlags=0x30)):
            with self.assertRaises(ValueError):
                route(self.held,dict(self.target,**override),**state)
        for changes in (dict(count=-1),dict(count=33),dict(lookup=256),dict(last_id=-1),
                        dict(active=1),dict(flags=FLAGS|32),dict(ability=10)):
            with self.assertRaises(ValueError):
                route(self.held,self.target,**dict(state,**changes))

    def test_local_counter(self):
        for current,next_value in ((0,1),(1,2),(0xfffffffe,0xffffffff),(0xffffffff,1)):
            self.assertEqual(supplied_or_next(0,current),(next_value,next_value))
            self.assertEqual(supplied_or_next(0x20,current),(0x20,current))
        with self.assertRaises(ValueError):
            supplied_or_next(1,1<<32)

    def test_relative_edges(self):
        for instruction,op in (("75fe","75"),("0f84faffffff","0f84"),("e8fbffffff","e8"),
                               ("488d3df9ffffff","488d3d")):
            code = bytes.fromhex(instruction)
            relative(code,TEXT_RVA,op,TEXT_RVA)
            with self.assertRaises(ValueError):
                relative(code,TEXT_RVA,op,TEXT_RVA+1)
            with self.assertRaises(ValueError):
                relative(code[:-1],TEXT_RVA,op,TEXT_RVA)
