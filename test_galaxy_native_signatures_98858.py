from struct import pack
from unittest import TestCase

from galaxy_native_signatures_98858 import START, call_arities, registrations


def sample(count=1,desc=0x4120b50,first=115):
    block = bytes.fromhex("4881ec98000000")
    block += bytes((0x41,0xb1,45,0xc6,0x44,0x24,0x20,first,0x41,0xb0,count))
    for op,addr in ((b"\x48\x8d\x15",0x2900000),(b"\x48\x8d\x0d",desc)):
        block += op+pack("<i",addr-(START+len(block)+7))
    block += b"\xe8"+pack("<i",0x200e0a0-(START+len(block)+5))
    return block+bytes.fromhex("4881c498000000c3")


class SignatureTests(TestCase):
    def test_relocations_and_placeholder(self):
        self.assertEqual(registrations(sample()),[(0x2900000,"-","s")])
        self.assertEqual(registrations(sample(0,first=45)),[(0x2900000,"-","")])

    def test_reject_unknown_or_inconsistent_writes(self):
        raw = sample()
        for malformed in (sample(0),sample(2),sample(desc=0x4120b68),raw[:-1],
                          raw[:7]+b"\x90"+raw[7:],raw[:7]+raw[7:10]+raw[7:],
                          raw[:7]+raw[10:],raw[:7]+raw[7:8]+raw[-8:]):
            with self.assertRaises(ValueError):
                registrations(malformed)

    def test_arity(self):
        words = [b"a",b"(",b"b",b"(",b")",b",",b"(",b"x",b"+",b"y",b")",
                 b",",b'","',b")",b";",b"b",b"(",b")"]
        events = ((None,0,64 if w.isalpha() else 70 if w.startswith(b'"') else 94,w) for w in words)
        self.assertEqual(call_arities(events,{"a","b"}),{("a",3):1,("b",0):2})
        with self.assertRaises(ValueError):
            call_arities([(None,0,94,b"(")],{})
