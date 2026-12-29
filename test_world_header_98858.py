"""Independent CRC check plus optional corruption tests on pinned static inputs."""
from pathlib import Path
import os
import unittest

from world_header_98858 import inspect, native, sensitivity, TEXT_BASE


def crc(buf):
    acc = 0xffffffff
    for byte in buf:
        acc ^= byte
        for _ in range(8):
            acc = (acc >> 1) ^ (0xedb88320 if acc & 1 else 0)
    return acc ^ 0xffffffff


class TestWorldHeader(unittest.TestCase):
    def test_synthetic(self):
        def sample(head):
            data = bytes.fromhex('9bf01b8302000000') + head.to_bytes(4,'little') + bytes.fromhex('030000004952ed23')
            slot = crc(data)
            return slot, crc(bytes([72])+slot.to_bytes(4,'big')+bytes(284))
        for word in (0,64,0x13f51cab,0xffffffff):
            a,b = sample(0xffffffff)
            c,d = sample(word)
            self.assertEqual(sensitivity(word),dict(slot_xor=f'{a^c:08x}', counted_vector_crc_xor=f'{b^d:08x}'))

    # Defined only with local pins: an undeclared skip fails the complete corpus.
    if os.getenv('HOTS_98348_PE') and os.getenv('HOTS_98348_TEXT'):
        def test_reject_drift(self):
            pe,static = [Path(os.environ['HOTS_98348_'+key]) for key in ('PE','TEXT')]
            native(pe,static)
            buf = bytearray(static.read_bytes())
            def code(a,n):
                return buf[a-TEXT_BASE:a-TEXT_BASE+n]
            self.assertEqual(inspect(code)['next_world_offsets'],[4,8,12,16])
            for a in (0x975d16,0x97637f,0x97db77,0x97961c,0x9873e0,0x985d71,0xdb9d15,0xdba029,0x983caa,0x97555b):
                with self.subTest(rva=hex(a)):
                    buf[a-TEXT_BASE] ^= 1
                    with self.assertRaises(ValueError):
                        inspect(code)
                    buf[a-TEXT_BASE] ^= 1
