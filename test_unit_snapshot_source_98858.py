import unittest

from unit_snapshot_source_98858 import position_source


class SnapshotRoute(unittest.TestCase):
    tag = (17 << 22) | 3

    def route(self, flag=111, stored=None, limit=18, status=0, a=0, b=0):
        return position_source(flag,self.tag,limit,self.tag if stored is None else stored,status,a,b)

    def test_signed_test(self):
        for v in (-128,-1,0):
            self.assertEqual(self.route(status=v),"unit")
        for v in (1,127):
            self.assertEqual(self.route(status=v),"descriptor")

    def test_slot_outside_count_and_recycle(self):
        self.assertEqual(self.route(limit=17),"descriptor")
        self.assertEqual(self.route(stored=self.tag-1),"descriptor")
        self.assertEqual(self.route(stored=self.tag+(1<<22)),"descriptor")

    def test_skipped_and_unresolved(self):
        self.assertIsNone(self.route(flag=0x40))
        self.assertEqual(self.route(flag=0x20),"descriptor")
        for tag in (0,0xffffffff):
            self.assertEqual(position_source(111,tag,1024,tag,0,0,0),"descriptor")

    def test_flag_one(self):
        for a,b in [(16,0),(0,16),(16,16)]:
            self.assertEqual(self.route(a=a,b=b),"descriptor")
            self.assertEqual(self.route(flag=110,a=a,b=b,status=1),"unit")
        self.assertEqual(self.route(a=15,b=15),"unit")
        self.assertEqual(self.route(flag=110,stored=0),"descriptor")
