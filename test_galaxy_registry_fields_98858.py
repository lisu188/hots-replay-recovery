import unittest
from struct import pack,pack_into

from galaxy_registry_fields_98858 import (Link, Players, Sound, Timer, Units, after_hash,
                                           capture, immediate, payload)
from galaxy_sync47_98858 import objects, string_payload


class RegistryFields(unittest.TestCase):
    def test_players(self):
        raw=bytes(range(0x20))
        self.assertEqual(payload(11,capture(11,raw)),raw[16:20])
        self.assertEqual(immediate(11),Players(0))
        self.assertEqual(after_hash(11,raw),raw)

    def test_units(self):
        raw=bytearray(range(0x30))
        pack_into("<I",raw,0x18,2)
        pack_into("<Q",raw,0x28,0x321)
        tags=bytes.fromhex("0100400002008000")
        for lookup in ({},{0x321:tags[:7]}):
            with self.assertRaises(ValueError):
                capture(22,bytes(raw),arrays=lookup)
        result=capture(22,bytes(raw),arrays={0x321:tags+b"extra"})
        self.assertEqual(result,Units(0x1716151413121110,(0x400001,0x800002)))
        self.assertEqual(result.encode(),bytes(raw[16:28])+tags)
        self.assertEqual(immediate(22),capture(22,bytes(0x30)))

    def test_timer_permutation_and_sign(self):
        raw=bytearray(range(0x24))
        raw[20]=128
        post=after_hash(19,bytes(raw))
        self.assertEqual(post[20:24],bytes.fromhex("80ffffff"))
        self.assertEqual(raw[21],21)
        out=capture(19,bytes(raw))
        self.assertEqual(out.encode(),bytes((16,128,17,18,19))+bytes(range(24,36)))
        self.assertEqual(out,capture(19,post))
        self.assertEqual(after_hash(19,bytes(range(36)))[20:24],bytes([20,0,0,0]))

    def test_timer_initializer(self):
        raw=bytearray([0xcc]*36)
        pack_into("<IQ",raw,16,256,1)
        pack_into("<Q",raw,28,0)
        self.assertEqual(immediate(19),capture(19,bytes(raw)))
        self.assertEqual(immediate(19).encode(),bytes([0,1,1])+bytes(14))

    def test_absent_link_and_unknown(self):
        self.assertEqual(capture(16,bytes(24)).encode(),b"\xff\xff")
        with self.assertRaisesRegex(ValueError,"catalog"):
            capture(16,bytes(range(24)))
        with self.assertRaises(ValueError):
            Link(65536).encode()
        with self.assertRaises(ValueError):
            immediate(16)

    def test_same_descriptor_and_sound_padding(self):
        s=bytearray(range(212))
        pack_into("<Q",s,152,42)
        catalog={42:bytes(64)+b"\x0a\x34"}
        sound=capture(15,bytes(s),catalog=catalog)
        link=capture(16,bytes(16)+pack("<Q",42),catalog=catalog)
        self.assertEqual(sound.link,link)
        b=sound.encode()
        self.assertEqual(len(b),50)
        self.assertEqual(b,b"\x0a\x34"+bytes(s[160:175]+s[176:201]+s[204:212]))
        s[175]^=1
        self.assertEqual(sound,capture(15,bytes(s),catalog=catalog))
        post=after_hash(15,bytes(s))
        self.assertEqual(post[201:204],bytes([255])*3)
        self.assertEqual(sound,capture(15,post,catalog=catalog))

    def test_ordered_registry(self):
        rows=[(1,0,1,k,t) for k,t in ((11,Players(3)),(15,Sound(Link(4),bytes(31),bytes(17))),
              (16,Link(None)),(17,b"example"),(19,immediate(19)),(22,Units(0,(22,))))]
        raw=objects(123,0,rows)
        mem=pack("<III",123,8,0)
        for k,b in ((11,pack("<I",3)),(15,pack("<H",4)+bytes(48)),(16,b"\xff\xff"),
                    (17,string_payload(b"example")),(19,bytes([0,1,1])+bytes(14)),(22,pack("<QII",0,1,22))):
            mem+=pack("<HHHB",1,0,1,k)+b
        self.assertEqual(raw,mem)

    def test_unsupported(self):
        for kind,body in ((15,b"silent"),(19,Timer(bytes(5),bytes(10))),(11,Units(0,())),
                          (16,Link(-1)),(22,Units(0,(-1,))),(21,Players(1))):
            with self.assertRaises(ValueError):
                payload(kind,body)
        for kind in (15,16,19,22,11):
            with self.assertRaises(ValueError):
                capture(kind,bytes(12))
