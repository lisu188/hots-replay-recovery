"""Synthetic framing tests. No replay needed."""
from struct import pack
import unittest

from audit_startup_members_98858 import check_stream, split
from encoders import encode_header
from native_replay_header import decode_header879, encode_header879, replace_existing_int
from opening_birth_wire import target_protocol
from startup_members_98858 import header, modern_records


def record(t, kind, slot, name=b"", color=None):
    prefix = pack("<IBB", t, kind, slot)
    return prefix+(b"" if color is None else pack("<I", color))+pack("<H", len(name))+name


class Startup(unittest.TestCase):
    def test_numeric_and_named_header_encoders_agree_on_duration(self):
        p = target_protocol()
        raw = encode_header(header(19732), p)
        self.assertEqual(len(raw), 119)
        view = decode_header879(raw)
        for t in (10835, 19732, 32341):
            self.assertEqual(encode_header879(replace_existing_int(view, [3], t)), encode_header(header(t), p))
        self.assertEqual(view.value[3], 19732)
        self.assertEqual(encode_header879(view), raw)
        for invalid in (-1, 2**32, True, 1.0):
            with self.assertRaises(ValueError):
                header(invalid)

    def test_record_zero_uses_same_bounded_shape_as_join_or_leave(self):
        name = "ć".encode()
        entries = [(4, k, 0, name) for k in (0, 1, 2)]
        entries.extend([(7, 5, 16, b""), (6, 3, 16, b"")])
        data = b"".join(record(*r) for r in entries)
        self.assertEqual(modern_records(data, 7), entries)
        self.assertEqual(len(split(data, False)), len(entries))

    def test_truncation_name_and_slot_fail_closed(self):
        data = record(10, 0, 4, b"abc")
        for value in [data[:i] for i in range(len(data))]+[
                data+b"\xff", record(10, 4, 4, b"x"), record(11, 0, 4, b"abc"),
                record(10, 0, 16, b"abc"), record(1, 2, 8), record(10, 3, 16, b"x"),
                record(2, 5, 4), record(4, 1, 10, b"\xff"), record(4, 0, 1, b"x"*1025)]:
            with self.subTest(length=len(value)), self.assertRaises(ValueError):
                modern_records(value, 10)

    def test_independent_inverse_retains_name_order_and_colors(self):
        older = record(9, 1, 2, b"abc", 1)+record(3, 2, 2, b"abc", 4)
        one, two = record(9, 1, 2, b"abc"), record(3, 2, 2, b"abc")
        check_stream(older, one+two, [1, 4])
        for raw, colors in ((one, [1, 4]), (two+one, [1, 4]), (one+two, [4, 1]),
                            (one+two, [True, 4]), (one+two, [1, -1]), (one+two, [1]),
                            (one+two[:-1]+b"x", [1, 4]), (one+two[:-1], [1, 4])):
            with self.assertRaises(ValueError):
                check_stream(older, raw, colors)
