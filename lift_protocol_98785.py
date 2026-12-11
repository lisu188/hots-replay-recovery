"""Measure the 98348 to 98785 replay-protocol lift from the two client executables.

The verifier reads bytes only. It never loads, maps or runs either executable.
It checks that the native schema tables, the replay protocol program and the
aligned protocol window keep their 98348 bytes in 98785, apart from code
pointers into .text. That establishes the wire schemas only: catalogs, map and
mod handles, checksums and code behaviour need their own measurements.
"""

import hashlib
import json
import struct
from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

OLD_PE = (53573840, 'efdf5a2f13dfe4f66a63f525f4d4ae3c953064232c60da74b4e6540aa534dca9')
NEW_PE = (53571792, 'e85cd9bd26746c0404956ccd187595dc5abfcb2c1a12c3c27ea06396ce360255')
BSN_HEADER = struct.Struct('>5I')


@dataclass(frozen=True)
class Spec:
    old_version: str
    new_version: str
    tables: tuple        # (name, old file offset, bytes, sha256, declared type count)
    program: tuple       # (old RVA, bytes, sha256)
    window: tuple        # old RVA range: member names, slots, accessor, program and later protocol tables
    accessor: tuple      # (old RVA, 8-byte words)
    anchors: dict        # label -> (old RVA of a DWORD slot, value)
    member_names: tuple


SPEC = Spec(
    old_version='2.57.0.98348',
    new_version='2.57.1.98785',
    tables=(
        ('native_main', 43169040, 391633, 'ce3b1f764575730f2c08c89eed73ea843ec4cc702b727c9577ca071ce610e741', 8330),
        ('native_second', 44180528, 374767, 'be18239cfccd7c70df267a1dad1cc1c6fa36589be4b37c386d458c3d69e3fed3', 7892),
    ),
    # The replay protocol program behind the native game, tracker and setup schemas.
    program=(0x27C6960, 13744, '245aba71f1702e6bae480924df478c8479978e54c383dff4757eb40863932b2f'),
    # Starts at 'replay.details'; ends at the first word that is neither identical nor a .text pointer.
    window=(0x27BDE20, 0x27CBA10),
    accessor=(0x27BECB0, 3989),
    # DWORD slots read by existing native verifiers, with their 98348 values.
    anchors={
        'selection_payload_root': (0x27BEB7C, 303),
        'setup_root': (0x27BEC74, 775),
        'map_mod_comparison_root': (0x27BEC98, 815),
        'tracker_born_root': (0x27C9F3C, 933),
        'tracker_init_root': (0x27C9F54, 970),
        'game_event_id_enum': (0x27C9FAC, 138),
    },
    member_names=('replay.attributes.events', 'replay.details', 'replay.event.info', 'replay.game.events',
                  'replay.initData', 'replay.load.info', 'replay.local.battlelobby', 'replay.message.events',
                  'replay.resumable.events', 'replay.server.battlelobby', 'replay.smartcam.events',
                  'replay.sync.events', 'replay.sync.history', 'replay.tracker.events'),
)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def pinned(path, identity):
    """Read a whole file, requiring the stated size and SHA-256 and an unchanged stat identity."""
    path = Path(path)
    before = path.stat()
    data = path.read_bytes()
    after = path.stat()
    check((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'Input changed while reading')
    check((len(data), hashlib.sha256(data).hexdigest()) == identity, 'Unexpected whole input')
    return data


class Image:
    """Section-table view of a PE32+ image held as bytes."""

    def __init__(self, raw):
        check(raw[:2] == b'MZ', 'Missing MZ header')
        nt, = struct.unpack_from('<I', raw, 60)
        check(raw[nt:nt + 4] == b'PE\0\0', 'Missing PE signature')
        count, = struct.unpack_from('<H', raw, nt + 6)
        optional_size, = struct.unpack_from('<H', raw, nt + 20)
        check(struct.unpack_from('<H', raw, nt + 24)[0] == 0x20B, 'Expected a PE32+ image')
        self.raw = raw
        self.base, = struct.unpack_from('<Q', raw, nt + 24 + 24)
        table = nt + 24 + optional_size
        self.sections = []
        for i in range(count):
            name = raw[table + 40 * i:table + 40 * i + 8].rstrip(b'\0').decode('ascii')
            vsize, va, rsize, pos = struct.unpack_from('<IIII', raw, table + 40 * i + 8)
            check(pos + rsize <= len(raw), 'Section outside file')
            self.sections.append((name, va, vsize, pos, rsize))

    def section(self, name):
        found = [s for s in self.sections if s[0] == name]
        check(len(found) == 1, 'Expected one section ' + name)
        return found[0]

    def read(self, rva, size):
        for name, va, vsize, pos, rsize in self.sections:
            if va <= rva and rva + size <= va + min(vsize, rsize):
                return self.raw[pos + rva - va:pos + rva - va + size]
        raise ValueError('Unbacked RVA %#x' % rva)

    def rva_of(self, offset, size):
        for name, va, vsize, pos, rsize in self.sections:
            if pos <= offset and offset + size <= pos + min(vsize, rsize):
                return name, va + offset - pos
        raise ValueError('File range outside sections')

    def text_pointer(self, value):
        """True when an 8-byte value is a virtual address inside .text."""
        name, va, vsize, pos, rsize = self.section('.text')
        return self.base + va <= value < self.base + va + vsize

    def file_version(self):
        """Return the single FileVersion string of the version resource."""
        key = 'FileVersion\0'.encode('utf-16-le')
        name, va, vsize, pos, rsize = self.section('.rsrc')
        rsrc = self.raw[pos:pos + rsize]
        at = rsrc.find(key)
        check(at >= 0 and rsrc.find(key, at + 1) < 0, 'Expected one FileVersion entry')
        start = at + len(key)
        start += -start % 4
        end = rsrc.find(b'\0\0', start)
        while end >= 0 and (end - start) % 2:
            end = rsrc.find(b'\0\0', end + 1)
        check(end > start, 'Unterminated FileVersion value')
        return rsrc[start:end].decode('utf-16-le')


def unique_offset(blob, haystack):
    """Return the only offset where a blob occurs."""
    first = haystack.find(blob)
    check(first >= 0, 'Blob absent')
    check(haystack.find(blob, first + 1) < 0, 'Blob occurs more than once')
    return first


def bsn_types(blob):
    """Check a BSN container's declared extent and return its type count."""
    version, _, count, type_size, dump_size = BSN_HEADER.unpack_from(blob)
    check(1 <= version <= 16 and 1 <= count <= 20000, 'Invalid BSN header')
    check(20 + 8 * count + type_size + dump_size == len(blob), 'BSN extent differs')
    return count


def classify(old, new, old_words, new_words, *, start=0, string_slots=(), shift=0):
    """Compare aligned words, allowing code pointers and explicitly named literal pointers to move."""
    check(len(old_words) == len(new_words) and len(old_words) % 8 == 0, 'Window lengths differ')
    counts = Counter()
    deltas = Counter()
    strings = []
    labels = dict(string_slots)
    for i in range(0, len(old_words), 8):
        a, = struct.unpack_from('<Q', old_words, i)
        b, = struct.unpack_from('<Q', new_words, i)
        pointers = old.text_pointer(a) and new.text_pointer(b)
        if start + i in labels:
            label = labels[start + i]
            literal = label.encode('ascii') + b'\0'
            targets = (a - old.base, b - new.base)
            check(targets[1] - targets[0] == shift, 'Wrong data-pointer displacement')
            for image, rva in zip((old, new), targets):
                _, first, vsize, _, rsize = image.section('.rdata')
                check(first <= rva <= first + min(vsize, rsize) - len(literal)
                      and image.read(rva, len(literal)) == literal, 'Expected .rdata string differs')
            strings.append(dict(slot=hex(start+i), old_rva=hex(targets[0]), new_rva=hex(targets[1]), value=label))
        elif a == b:
            counts['identical_text_pointer' if pointers else 'identical'] += 1
        else:
            check(pointers, 'Unexplained word difference at window offset %#x' % i)
            counts['relocated_text_pointer'] += 1
            deltas[b - a] += 1
    result = dict(words=len(old_words) // 8, identical=counts['identical'],
                identical_text_pointers=counts['identical_text_pointer'],
                relocated_text_pointers=counts['relocated_text_pointer'],
                pointer_deltas=[dict(delta=d, words=n) for d, n in sorted(deltas.items())])
    if strings:
        result['relocated_string_pointers'] = strings
    return result


def measure(old_raw, new_raw, spec=SPEC, *, string_slots=()):
    old, new = Image(old_raw), Image(new_raw)
    versions = dict(old=old.file_version(), new=new.file_version())
    check(versions == dict(old=spec.old_version, new=spec.new_version), 'Unexpected client versions')
    tables = []
    for name, offset, size, digest, types in spec.tables:
        blob = old_raw[offset:offset + size]
        check(hashlib.sha256(blob).hexdigest() == digest, 'Pinned old table differs: ' + name)
        check(bsn_types(blob) == types, 'Unexpected type count: ' + name)
        moved = unique_offset(blob, new_raw)
        old_section, old_rva = old.rva_of(offset, size)
        new_section, new_rva = new.rva_of(moved, size)
        check(old_section == new_section == '.rdata', 'Table outside .rdata: ' + name)
        tables.append(dict(name=name, bytes=size, sha256=digest, types=types, identical=True,
                           old_file_offset=offset, new_file_offset=moved,
                           old_rva=hex(old_rva), new_rva=hex(new_rva), rva_delta=new_rva - old_rva))
    rva, size, digest = spec.program
    program = old.read(rva, size)
    check(hashlib.sha256(program).hexdigest() == digest, 'Pinned old program differs')
    rdata = new.section('.rdata')
    new_rva = rdata[1] + unique_offset(program, new_raw[rdata[3]:rdata[3] + min(rdata[2], rdata[4])])
    delta = new_rva - rva
    start, end = spec.window
    check(start <= spec.accessor[0] and spec.accessor[0] + 8 * spec.accessor[1] <= rva and rva + size <= end,
          'Window must contain the accessor table and the program')
    check(all(start <= slot and slot + 4 <= end for slot, _ in spec.anchors.values()), 'Anchor outside window')
    check(old.read(start, 15) == b'replay.details\0', 'Window does not start at the member names')
    names = old.read(start, spec.accessor[0] - start)
    present = sorted(n for n in spec.member_names if (n.encode('ascii') + b'\0') in names)
    check(present == sorted(spec.member_names), 'Replay member names differ')
    check(len(dict(string_slots)) == len(string_slots) and
          all(start <= slot <= end - 8 and (slot-start) % 8 == 0 for slot, _ in string_slots),
          'Invalid string slot list')
    window = classify(old, new, old.read(start, end - start), new.read(start + delta, end - start),
                      start=start, string_slots=string_slots, shift=delta)
    accessor_bytes = 8 * spec.accessor[1]
    accessor = classify(old, new, old.read(spec.accessor[0], accessor_bytes),
                        new.read(spec.accessor[0] + delta, accessor_bytes),
                        start=spec.accessor[0], string_slots=string_slots, shift=delta)
    anchors = {}
    for label, (slot, value) in spec.anchors.items():
        pair = [struct.unpack('<I', image.read(slot + shift, 4))[0] for image, shift in ((old, 0), (new, delta))]
        check(pair == [value, value], 'Anchor slot differs: ' + label)
        anchors[label] = dict(old_rva=hex(slot), new_rva=hex(slot + delta), value=value)
    return dict(
        format='hots-replay-protocol-lift-%s-to-%s-v1' % (versions['old'].split('.')[-1], versions['new'].split('.')[-1]),
        executables=dict(old=dict(bytes=len(old_raw), sha256=hashlib.sha256(old_raw).hexdigest(),
                                  file_version=versions['old']),
                         new=dict(bytes=len(new_raw), sha256=hashlib.sha256(new_raw).hexdigest(),
                                  file_version=versions['new'])),
        native_schema_tables=tables,
        protocol_program=dict(bytes=size, sha256=digest, identical=True, old_rva=hex(rva), new_rva=hex(new_rva),
                              rva_delta=delta),
        aligned_window=dict(old_rva=[hex(start), hex(end)], new_rva=[hex(start + delta), hex(end + delta)], **window),
        accessor_table=dict(old_rva=hex(spec.accessor[0]), new_rva=hex(spec.accessor[0] + delta), **accessor),
        replay_member_names=present,
        anchor_slots=anchors,
        established=['native schema table bytes', 'replay protocol program bytes',
                     ('aligned protocol window apart from relocated .text pointers and verified .rdata string pointers'
                      if string_slots else 'aligned protocol window apart from relocated .text pointers'), 'replay member names',
                     'root and enum anchor slots'],
        not_established=['pointer targets execute equivalent code', 'catalog or script data',
                         'map, mod and dependency handles or checksums', 'synchronization behaviour',
                         'native playback'],
        executables_loaded_or_run=False,
    )


def main(argv=None):
    parser = ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('old_exe', type=Path, help='restored original 98348 client executable')
    parser.add_argument('new_exe', type=Path, help='98785 client executable')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(argv)
    result = measure(pinned(args.old_exe, OLD_PE), pinned(args.new_exe, NEW_PE))
    text = json.dumps(result, indent=2) + '\n'
    if args.output:
        with args.output.open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(text)
    print(text, end='')
    return result


if __name__ == '__main__':
    main()
