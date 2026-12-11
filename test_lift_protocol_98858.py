import struct
import unittest

from lift_protocol_98785 import Image, measure
from lift_protocol_98858 import relocated_slots
from test_lift_protocol_98785 import BASE, RDATA_POS, RDATA_VA, SHIFT, case


class Lift98858Tests(unittest.TestCase):
    def test_string_pointer_requires_matching_label_and_shift(self):
        old, new, spec = case()
        old, new = bytearray(old), bytearray(new)
        cell = RDATA_POS + 0x140
        slot = RDATA_VA + 0x140
        target = BASE + RDATA_VA + 0x100
        struct.pack_into("<Q", old, cell, target)
        struct.pack_into("<Q", new, cell + SHIFT, target + SHIFT)
        labels = [(slot, "replay.details")]
        window = measure(old, new, spec, string_slots=labels)["aligned_window"]
        self.assertEqual(window["relocated_string_pointers"][0]["value"], "replay.details")
        for invalid in ([(slot, "replay.detail")], labels * 2, [(slot+1, "replay.details")], []):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                measure(old, new, spec, string_slots=invalid)
        struct.pack_into("<Q", new, cell + SHIFT, target + SHIFT + 1)
        with self.assertRaisesRegex(ValueError, "displacement"):
            measure(old, new, spec, string_slots=labels)

    def test_requires_real_dir64_relocation(self):
        raw = bytearray(case()[0])
        directory = 0x40 + 24 + 112 + 5*8
        struct.pack_into("<II", raw, directory, RDATA_VA + 0x300, 12)
        for kind in (0, 3, 10):
            struct.pack_into("<IIHH", raw, RDATA_POS + 0x300, RDATA_VA, 12, kind << 12 | 0x140, 0)
            image = Image(bytes(raw))
            if kind == 10:
                self.assertEqual(relocated_slots(image, {RDATA_VA+0x140}), ["0x2140"])
            else:
                with self.assertRaisesRegex(ValueError, "Absent PE relocation"):
                    relocated_slots(image, {RDATA_VA+0x140})
