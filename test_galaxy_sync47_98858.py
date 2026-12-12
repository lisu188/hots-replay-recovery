from dataclasses import replace
from unittest import TestCase
from zlib import crc32

from galaxy_sync47_98858 import (ScriptState, ThreadBody, BucketItem, threads, objects,
                                  string_payload, bucket_tail, full_input, table_crc)


def le(n,size=4):
    return n.to_bytes(size,"little")


def independent_table():
    out=[]
    for i in range(256):
        x=i
        for bit in range(8):
            x=(x>>1)^(0xedb88320 if x&1 else 0)
        out.append(x)
    return out


class Slot47(TestCase):
    def setUp(self):
        self.script=ScriptState(b"q",b"abcdefghi",9,b"0123456789",b"ref",tuple(range(8)))

    def test_stack_extents_include_sentinels_once(self):
        self.assertEqual(self.script.encode(),le(1)+b"q"+le(9)+b"abcdefghi"+le(9)
                         +le(6)+b"0123456789"+le(1)+b"ref"+b"".join(le(i) for i in range(8)))
        for args in (dict(head=10),dict(stack=b"abc"),dict(references=b"x"),dict(words=(0,)*7)):
            with self.assertRaises(ValueError):
                replace(self.script,**args).encode()

    def test_trailer_not_in_storage_order(self):
        from galaxy_sync47_98858 import trailer_fields
        memory=bytes.fromhex("0100040006000800020000000300050007000900")
        self.assertEqual(trailer_fields(memory),tuple(range(1,10)))
        with self.assertRaises(ValueError):
            trailer_fields(memory[:-1])

    def test_thread_gate_and_header(self):
        body=ThreadBody((10,11,12,13,14),15,16,b"",b"xyz",(17,18))
        rows=[(3,1,2,body),(7,5,6,None)]
        tail=(1,2,3,4,5,6,7,8,9)
        expected=(le(2)+le(2)+le(3)+le(1,2)+le(2,2)+b"".join(le(i) for i in range(10,15))
                  +le(15,2)+le(16)+b"\0\x01"+le(3)+b"xyz"+le(17)+le(18)
                  +le(7)+le(5,2)+le(6,2)+le(1,2)+le(2)+b"".join(le(i,2) for i in range(3,10)))
        self.assertEqual(threads(2,rows,tail),expected)
        with self.assertRaisesRegex(ValueError,"Inactive"):
            threads(0,rows,tail)
        with self.assertRaisesRegex(ValueError,"Missing"):
            threads(2,[rows[0],(1<<21,5,6,None)],tail)

    def test_registry_high_water_and_free_rows(self):
        raw=objects(123,2,[(9,0,0,255,None),(2,5,3,17,b"value")])
        self.assertEqual(raw[:12],le(123)+le(4)+le(2))
        self.assertEqual(raw[12:26],bytes.fromhex("090000000000ff02000500030011"))
        self.assertEqual(raw[26:],string_payload(b"value"))
        self.assertEqual(string_payload(None),b"\0")
        self.assertEqual(raw[26],1)
        self.assertEqual(len(raw),31)

    def test_unreconstructed_object_is_fatal(self):
        for kind,body in ((15,b"sound"),(11,None),(255,b"extra"),(17,None),(17,b""),(17,b"a\0b")):
            with self.assertRaises(ValueError):
                objects(0,0,[(1,0,1,kind,body)])

    def test_key_strings_and_index_width(self):
        item=BucketItem(b"",0x1234,b"a",b"",tuple(range(4)),(1,0xface),(5,6,7))
        expected=(le(0x18273645)+le(0x1234)+le(2)+b"a\0"+le(1)+b"\0"
                  +b"".join(le(i) for i in range(4))+le(2)+b"\x01\0\xce\xfa"+le(5)+le(6)+le(7))
        self.assertEqual(item.encode(),expected)
        self.assertEqual(bucket_tail([[],[item]],1,[b""]),le(2)+le(1)+expected+le(1)+le(0x18273645))
        with self.assertRaises(ValueError):
            replace(item,first=b"x\0").encode()

    def test_native_byte_recurrence(self):
        for raw in (b"",b"123456789",bytes(range(256))*3,self.script.encode()):
            self.assertEqual(table_crc(independent_table(),raw),crc32(raw))

    def test_cache_order_changes_full_crc(self):
        shots=[]
        for a,b in ((0x10002,0x10003),(0x10003,0x10002)):
            data=b"\0"+le(0)+le(a)+b"example\0"+le(9)+le(b)+b"example\0"
            script=ScriptState(b"\x03\x09\0\0\x03\x19\0\0",data,25,bytes(4),bytes(2),(0,)*8)
            shots.append(full_input(script,(0,(),(0,)*9),(0,0,[(1,0,1,17,b"example")]*2),((),0,())))
        self.assertEqual([len(s) for s in shots],[175,175])
        self.assertEqual([crc32(s) for s in shots],[0x01bc46cc,0xeabe698f])
        self.assertEqual([i for i,(a,b) in enumerate(zip(*shots)) if a!=b],[21,37])
