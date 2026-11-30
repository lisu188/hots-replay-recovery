import hashlib
import struct
import tempfile
import unittest
from pathlib import Path

import lift_protocol_98785 as lift

BASE = 0x140000000
RDATA_VA, RDATA_POS = 0x2000, 0x1400
RSRC_VA, RSRC_POS = 0x3000, 0x2400
TEXT_POINTER = BASE + 0x1010
SHIFT = 0x10  # bytes inserted at the start of the new .rdata
RELOCATION = 0x20  # code pointers move by this much in the new image


def bsn_blob(seed):
    body = bytes((seed * 7 + i * 13) & 0xff for i in range(80))
    return struct.pack('>5I', 7, 0, 1, 40, 40) + bytes(8) + body


def version_resource(version):
    key = 'FileVersion\0'.encode('utf-16-le')
    head = bytes(6) + key
    head += bytes(-len(head) % 4)
    return head + (version + '\0').encode('utf-16-le')


def rdata(new, table, program, *, window_word=0x1234, anchor=303, extra=b''):
    pointer = TEXT_POINTER + (RELOCATION if new else 0)
    names = b'replay.details\0replay.initData\0'
    names += bytes(0x40 - len(names))
    accessor = struct.pack('<QQ', window_word, pointer) + struct.pack('<II', anchor, 0) + struct.pack('<Q', pointer)
    after = struct.pack('<QQ', 7, pointer)
    data = table + bytes(0x100 - len(table)) + names + accessor + bytes(0x10) + program + after
    data = (bytes(SHIFT) if new else b'') + data
    return data + extra + bytes(-(len(data) + len(extra)) % 0x200)


def image(rdata_bytes, rsrc_bytes):
    nt = 0x40
    raw = bytearray(RSRC_POS + 0x200)
    raw[0:2] = b'MZ'
    struct.pack_into('<I', raw, 60, nt)
    raw[nt:nt + 4] = b'PE\0\0'
    struct.pack_into('<H', raw, nt + 6, 3)
    struct.pack_into('<H', raw, nt + 20, 0xF0)
    struct.pack_into('<H', raw, nt + 24, 0x20B)
    struct.pack_into('<Q', raw, nt + 48, BASE)
    table = nt + 24 + 0xF0
    for i, (name, va, size, pos) in enumerate(((b'.text', 0x1000, 0x1000, 0x400),
                                               (b'.rdata', RDATA_VA, 0x1000, RDATA_POS),
                                               (b'.rsrc', RSRC_VA, 0x200, RSRC_POS))):
        raw[table + 40 * i:table + 40 * i + 8] = name.ljust(8, b'\0')
        struct.pack_into('<IIII', raw, table + 40 * i + 8, size, va, size, pos)
    raw[RDATA_POS:RDATA_POS + len(rdata_bytes)] = rdata_bytes
    raw[RSRC_POS:RSRC_POS + len(rsrc_bytes)] = rsrc_bytes
    return bytes(raw)


def case(**new_options):
    table, program = bsn_blob(1), bytes(range(40, 104))
    old = image(rdata(False, table, program), version_resource('2.57.0.98348'))
    versions = new_options.pop('version', '2.57.1.98785')
    new = image(rdata(True, new_options.pop('table', table), program, **new_options), version_resource(versions))
    program_rva = RDATA_VA + 0x100 + 0x40 + 0x20 + 0x10
    spec = lift.Spec(
        old_version='2.57.0.98348', new_version='2.57.1.98785',
        tables=(('t', RDATA_POS, len(table), hashlib.sha256(table).hexdigest(), 1),),
        program=(program_rva, len(program), hashlib.sha256(program).hexdigest()),
        window=(RDATA_VA + 0x100, program_rva + len(program) + 0x10),
        accessor=(RDATA_VA + 0x140, 4),
        anchors={'root': (RDATA_VA + 0x150, 303)},
        member_names=('replay.details', 'replay.initData'))
    return old, new, spec


class LiftTests(unittest.TestCase):
    def test_moved_identical_tables_and_relocated_pointers(self):
        old, new, spec = case()
        result = lift.measure(old, new, spec)
        table, = result['native_schema_tables']
        self.assertEqual((table['new_file_offset'] - table['old_file_offset'], table['rva_delta']), (SHIFT, SHIFT))
        self.assertEqual(result['protocol_program']['rva_delta'], SHIFT)
        window = result['aligned_window']
        self.assertEqual((window['words'], window['identical'], window['relocated_text_pointers']), (24, 21, 3))
        self.assertEqual(window['pointer_deltas'], [dict(delta=RELOCATION, words=3)])
        self.assertEqual(result['accessor_table']['relocated_text_pointers'], 2)
        self.assertEqual(result['replay_member_names'], ['replay.details', 'replay.initData'])
        self.assertFalse(result['executables_loaded_or_run'])

    def test_changed_or_duplicated_table_is_refused(self):
        old, _, spec = case()
        changed = bytearray(bsn_blob(1))
        changed[60] ^= 1
        for label, options in (('changed', dict(table=bytes(changed))),
                               ('duplicate', dict(extra=bsn_blob(1)))):
            with self.subTest(label), self.assertRaises(ValueError):
                lift.measure(old, case(**options)[1], spec)

    def test_unexplained_words_are_refused(self):
        old, _, spec = case()
        rdata_pointer = BASE + RDATA_VA + 0x10
        for label, options in (('data', dict(window_word=0x1235)), ('rdata pointer', dict(window_word=rdata_pointer))):
            with self.subTest(label), self.assertRaisesRegex(ValueError, 'Unexplained word'):
                lift.measure(old, case(**options)[1], spec)

    def test_anchor_and_version_refusals(self):
        old, new, spec = case()
        with self.assertRaisesRegex(ValueError, 'Unexplained word'):
            lift.measure(old, case(anchor=304)[1], spec)
        expected = dict(spec.anchors, root=(spec.anchors['root'][0], 304))
        with self.assertRaisesRegex(ValueError, 'Anchor slot differs'):
            lift.measure(old, new, lift.Spec(**dict(vars(spec), anchors=expected)))
        with self.assertRaisesRegex(ValueError, 'Unexpected client versions'):
            lift.measure(old, case(version='2.57.0.98348')[1], spec)

    def test_bsn_extent_and_pinned_identity(self):
        blob = bsn_blob(2)
        self.assertEqual(lift.bsn_types(blob), 1)
        with self.assertRaises(ValueError):
            lift.bsn_types(blob + b'\0')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'x.bin'
            path.write_bytes(b'abc')
            self.assertEqual(lift.pinned(path, (3, hashlib.sha256(b'abc').hexdigest())), b'abc')
            with self.assertRaises(ValueError):
                lift.pinned(path, (3, '0' * 64))


if __name__ == '__main__':
    unittest.main()
