from unittest import TestCase

from galaxy_literal_cache_98858 import LiteralPool, exercise, offsets, script_sites
from sound_object_registry import ObjectRegistry


class CacheTests(TestCase):
    def setUp(self):
        self.r=ObjectRegistry()
        self.pool=LiteralPool(self.r,0x12348)

    def test_header_and_operand(self):
        a=self.pool.append(b"abc")
        self.assertEqual(self.pool.emit(a),b"\x03\x50\x23\x01")
        b=self.pool.append(b"x")
        self.assertEqual(self.pool.data,b"\0"*8+b"abc\0\x50\x23\x01\0"+b"\0"*4+b"x\0")
        self.assertEqual(b,a+12)
        self.assertEqual(self.r.live,{})

    def test_lazy_and_reverse_compilation_order(self):
        a,b,c=[self.pool.append(v) for v in (b"X",b"never",b"X")]
        self.assertEqual(self.pool.touch(c),0x10002)
        self.assertEqual(self.pool.touch(a),0x10003)
        self.assertEqual(self.pool.touch(a),0x10003)
        self.assertEqual(self.pool.cached(b),0)
        self.assertEqual(self.pool.teardown_order(),[0x10002,0x10003])
        self.assertEqual(self.r.live,{2:17,3:17})

    def test_reserved_empty(self):
        a=self.pool.append(b"")
        self.assertEqual(self.pool.emit(a),b"\x01")
        with self.assertRaises(ValueError):
            self.pool.touch(a)
        self.assertEqual(exercise([b"",b"!",b"!",b""]),2)

    def test_packed_forms(self):
        for op,skip in ((3,0),(78,2),(79,2),(114,2),(118,4),(125,2),(132,3)):
            self.assertEqual(offsets(bytes([op])+b"\xff"*skip+b"\x07\x80\x01"),[0x18007])
        self.assertEqual(offsets(b"\x7e\x11\x00\x02\x22\x01\x00"),[0x20011,0x122])
        for bad in (b"",b"\x01",b"\x03\x00",b"\x7e\x11\x00\x02\x22\x01"):
            with self.assertRaises(ValueError):
                offsets(bad)

    def test_reuse_and_stale_generation(self):
        self.r.allocate(15)
        self.r.retire_slot(2)
        a=self.pool.append(b"foo")
        self.assertEqual(self.pool.touch(a),0x20002)
        self.r.retire_slot(2)
        self.r.allocate(17)
        with self.assertRaisesRegex(ValueError,"Stale"):
            self.pool.touch(a)

    def test_bad_chain(self):
        self.pool.append(b"first")
        self.pool.append(b"last")
        self.pool.data[-13:-9]=b"\0"*4
        with self.assertRaisesRegex(ValueError,"chain"):
            self.pool.teardown_order()

    def test_capacity_boundary(self):
        pool=LiteralPool(self.r,0x300000-11)
        with self.assertRaisesRegex(ValueError,"capacity"):
            pool.append(b"ab")
        pool.append(b"a")
        with self.assertRaises(ValueError):
            self.pool.append(b"x\0y")

    def test_literal_sites(self):
        head='t = TriggerCreate("callback");'
        body=head+'\nFoo(t, "x", Bar(""));'
        self.assertEqual(script_sites([("t","callback",body)]),
                         [(True,b"callback"),(False,b"x"),(False,b"")])
        for bad in ('\n/*Foo(t,"x");*/','\nFoo(t, cond ? "x" : "y");','\nFoo(t,"x);'):
            with self.assertRaises(ValueError):
                script_sites([("t","callback",head+bad)])
