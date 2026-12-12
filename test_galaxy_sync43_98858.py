from dataclasses import replace
from unittest import TestCase
from zlib import crc32

from galaxy_sync43_98858 import (Generic, MapInit, NullEvent, Properties, Property, TimerEvent,
                                  Trigger, event_bytes, event_list, slot_input, trigger_table)
from galaxy_sync47_98858 import table_crc


def synthetic_table():
    out=[]
    for i in range(256):
        for _ in range(8):
            i=(i>>1)^(0xedb88320 if i&1 else 0)
        out.append(i)
    return out


TIMER=TimerEvent(0x1234abcd,1)
BODY=Trigger((8,12,16,20),b"trigger",0x78563412,(TIMER,MapInit()))
HEAD=((0x100000,1,2,None),(0x10000a,3,4,BODY),(0x200000,5,6,None))
TRAILER=bytes(range(20))


class Tests(TestCase):
    def test_explicit_null(self):
        self.assertEqual(event_list((NullEvent(),MapInit(),TIMER)),
                         bytes.fromhex("03000000 ff 0000 28 cdab3412 01000000"))
        for e in (None,0,False,b"x",TimerEvent(None,0),TimerEvent(0,False),TimerEvent(1,-1)):
            with self.assertRaises(ValueError):
                event_bytes(e)

    def test_table_traversal(self):
        # Entry zero has the wrong tag, entry one is live and entry two is beyond the limit.
        actual=slot_input((MapInit(),TIMER),(0xb6,0xa5),2,HEAD,TRAILER)
        expected=bytes.fromhex("""
            02000000 0000 28 cdab3412 01000000
            02000000 b6000000 a5000000
            02000000 03000000
            00001000 0100 0200 0a001000 0300 0400
            08000000 0c000000 10000000 14000000 f3f90517 12345678
            02000000 28 cdab3412 01000000 0000
            00002000 0500 0600
            0001 08090a0b 0c0d 0203 0e0f 0405 1011 0607 1213
        """)
        self.assertEqual(actual,expected)
        self.assertEqual(table_crc(synthetic_table(),actual),crc32(expected))

    def test_order_and_listener(self):
        args=[(TIMER,MapInit()),(20,8),2,HEAD,TRAILER]
        baseline=crc32(slot_input(*args))
        for i,v in ((0,args[0][::-1]),(1,args[1][::-1]),(0,(TimerEvent(TIMER.handle,0),MapInit())),
                    (1,(20,)),(4,bytes(20))):
            with self.subTest(i=i,v=v):
                self.assertNotEqual(baseline,crc32(slot_input(*(args[:i]+[v]+args[i+1:]))))

    def test_tag_shift_and_extent(self):
        for limit,rows in ((3,HEAD),(1,HEAD),(2,(HEAD[0],(0x20000a,3,4,BODY)))):
            with self.assertRaises(ValueError):
                trigger_table(limit,rows,TRAILER)
        with self.assertRaises(ValueError):
            trigger_table(0,(),TRAILER[:-1])

    def test_empty(self):
        self.assertEqual(slot_input((),(),0,(),bytes(20)),bytes(36))

    def test_generic_absent_and_empty(self):
        self.assertEqual(event_bytes(Generic(None,None)),bytes.fromhex("04 00 00000000"))
        self.assertEqual(event_bytes(Generic(b"example",Properties(0,()))),
                         bytes.fromhex("04 01 9a03f5ab 01000000 00000000 00000000"))

    def test_generic_chain(self):
        a,b=Property(None,255,1,2),Property(b"other",128,3,4)
        e=Generic(None,Properties(0x55,(b,a)))
        self.assertEqual(event_bytes(e),bytes.fromhex("""
              04 00 01000000 02000000 55000000
              01 0fc5546e 80 03000000 04000000
              00 ff 01000000 02000000
        """))
        with self.assertRaises(ValueError):
            event_bytes(Generic(None,Properties(0,(replace(a,byte14=256),))))

    def test_unresolved(self):
        for fields in (dict(compiled_index=None),dict(callback=b""),dict(callback=b"a\0b"),
                       dict(fields=(1,2,3)),dict(subscriptions=(None,))):
            with self.assertRaises(ValueError):
                replace(BODY,**fields).encode()
        with self.assertRaises(ValueError):
            slot_input((),None,0,(),TRAILER)
