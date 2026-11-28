"""Resolve descriptor bit 31 (hidden state) for the 172 opening units in build 98348.

The spatial descriptor sets bit 31 when the unit's hide counter at +0x4c is positive or
bit 4 of +0x3c or +0x41 is set. The hide setter selects the field by source (1: +0x3c,
2: +0x41, otherwise the counter) and refreshes the spatial entry only when the unit
becomes hidden; the unhide setter mirrors it. Galaxy UnitSetState(..., Hidden=10, ...)
uses source 1. Map placements are hidden at creation only through the UnitHidden object
flag (table index 4), and Galaxy UnitCreate requests never carry the creation-hide bit.
The pinned 98348 libraries and both Dragon Shire map scripts contain no reachable hide
call. Four further native paths (three counter paths in order or effect handling and
one source-2 path reached through a registered handler) are reported as remaining
conditions; they are not shown to act on an opening unit before loop 64.
"""

from argparse import ArgumentParser
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import struct
from xml.etree import ElementTree as ET

from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_unit_radii import check, pinned

PE = (53573840, 'efdf5a2f13dfe4f66a63f525f4d4ae3c953064232c60da74b4e6540aa534dca9')
TEXT = (36581376, '3ef739d3cda2f8c592fcbeb3a2fdb690224458c13916f1abc8d525191a32df83')
TEXT_RVA = 0xBA000
IMAGE_BASE = 0x140000000
BEFORE = 'fc02a41fdbf87bbc62cb29ec78ae11fc7476c2936a6574cfc7bbd171ab0d5d24'
MAPS = {'GateOrder': 'bda7aafd1d63c77b3b4d29ff2afee96da09a3104b54b4a1d625bb299607d9008',
        'SeasonedMarksman': 'fa349ed928b649ea203133237999e8d4202a6e13b328224619eb1399cff23d6c'}
OBJECTS = '5b1f268a147bc854a1d0321826f9e055f45aa690cb970f0e703c5e8cf01476a9'
FOOTPRINT_SLOTS = frozenset((5, 57, *range(61, 66), *range(108, 112), *range(165, 172)))
BIT = 1 << 31
HIDE, UNHIDE, UPDATE = 0x99e2b0, 0x99ecf0, 0x9aa400
WINDOWS = {
    'descriptor_seed': (0x9a866f, 0x9a8671, '52ee7bc49cb2b8661e54f8103f068838ea4bf5089db7626cad08a85a8a6dce66'),
    'descriptor_bit31': (0x9a88b9, 0x9a88d1, 'c0c46553748bdb79e5f82b50621145cfc70d9ae25c4365f9fff7fddfab0e92bd'),
    'hide_body': (0x99e2bd, 0x99e33f, '1e95146abd1d7687bb7101c90baa909a63aea7d6989f2dd97537c76fb403d082'),
    'unhide_body': (0x99ecfc, 0x99ed72, '2fbab9a53a52001d0e7985215a30d9ba318dacd00c3ac3d794c45b9c594fad14'),
    'setstate_handler': (0x2005424, 0x200544b, 'a6b8e66113621fc6f4ae7b8d05b7a8f732382235b119262320aaddd183d2bc88'),
    'setstate_switch': (0x20577f6, 0x2057818, 'c903923ce77066dbba823bf24f407c8343e787a44b2f69a2811aa4544388e768'),
    'setstate_hidden_case': (0x2057867, 0x205789f, '38b6c9ccb5929d79b5cba3a616a749374109658ffdcccf99431aa4c5009db525'),
    'hidden_constant': (0xaf138c, 0xaf13a1, 'c77ee77a7b831c93d9bc2b614a250a6038530ea424bef6022017c455342b0a5a'),
    'flag_parser_loop': (0xa2a01b, 0xa2a086, '7f2c63647d4543305d8f5f09a78de9133455547ffd1a9ed25f6f0a94ba27958b'),
    'flag_bit_apply': (0xa2ef71, 0xa2ef9c, '393d3cbbf6fa464f83f7a33eca16252d41e4e4559e881d340d847aba5e0a4348'),
    'placement_request_flags': (0xa2e3df, 0xa2e45a, '86a8c566f61c017ce0a0f5f0b445ac6e05d2b076484a7a86325186f4c4718c2e'),
    'placement_post_create': (0xa2e484, 0xa2e4ad, '3f1f7c89fed0ff608ed677cd95101bd490a93a3787c3eadabf850573d7d272df'),
    'creation_hide': (0x9bb3c3, 0x9bb3d8, '4a9b94657ea9086f790ab3adad3c70a8ffae1cc0e1ca2082a896e813836a7d57'),
    'galaxy_request_init': (0x205dfc3, 0x205e016, '39f5ade2509ba945a70cc94248b7582f46e755572cbbe7d2017465302e413a39'),
    'galaxy_request_flags': (0x205e03b, 0x205e054, '7a9835ed1ec48828292dc3c352dff83d70002cc2e0984a35238f5ffa4247ef6f'),
    'galaxy_allocate': (0x205e5c9, 0x205e607, '813064a8cd5d9b47e0903b0d339fd8fe4ec56b94c005887fd7a1c93f47563539'),
    'request_qword_init': (0x9b2f80, 0x9b2f8a, '535dc3f43eb1bf3de90bc749f8fde6489ff562039d5fea843f67ac1e99863337'),
}
CALLS = {0x99e311: 0x99d070, 0x99e319: 0x99cf80, 0x99e321: 0x99d1e0, 0x99e332: 0x99ac00, 0x99e33a: UPDATE,
         0x99ed2f: 0x99d070, 0x99ed37: 0x99cf80, 0x99ed3f: 0x99d1e0, 0x99ed65: 0x99ac00, 0x99ed6d: UPDATE,
         0x200543c: 0x20577d0, 0x2057884: HIDE, 0x205789a: UNHIDE, 0xaf139c: 0xaeea40, 0xa2e484: 0x996d90,
         0xa2e4a8: HIDE, 0x9bb3d3: HIDE, 0x205e011: 0x9b2f80, 0x205e5ef: 0xa44340, 0x205e602: 0x996d90}
HIDE_CALLERS = {0x9bb3d3: 'call', 0xa2e4a8: 'call', 0xbb8788: 'call', 0xbcbbcf: 'call', 0xbd350c: 'call',
                0xc4ed78: 'call', 0x2057884: 'jmp'}
UNHIDE_CALLERS = {0x9bbb9e: 'call', 0xaab319: 'call', 0xbb7d59: 'call', 0xbd1c95: 'call', 0xc4edb2: 'call',
                  0x205789a: 'jmp'}
LIBRARIES = {
    'ai.galaxy': 'f8f9a89061ec3bbee4d4f76e72b9d47df5059461badf8b26289aded31af71841',
    'ailib.galaxy': '242adcfd949f3862582a09ae397fb1019458051269180014cdd06c2abcf47de9',
    'ailib_h.galaxy': 'eec8b7072c8727ee470fb418afe5a43ddad7c9c2af3ab26930455f1262d40d5f',
    'gamedatahelperlib.galaxy': '947590b406ae9e2b6af956976c444455d081964c79b6d49dff57ad034acdc6d0',
    'gamedatahelperlib_h.galaxy': '701e4c47904b1c723ec618e62edf6c051e5a733263ca522aba82b15514f3e9fe',
    'gamelib.galaxy': 'a6384749fbe8f676cbd6ccb9ec1aeac004815d37a8e1c2f8f9f8f176b2bfca09',
    'gamelib_h.galaxy': '37119f45f6aa3ceefb3e435ee415ec2b2397cd4875c649467f0774bda6a63a22',
    'heroeslib.galaxy': '15f0314a1c48a0391e76e22360847e7ef0c91b12a29da15d79453045c175a683',
    'heroeslib_h.galaxy': '21d0147e00969baddb9e32e9d6bda3adc3bcb5c28f56fa52b4f4ba98e5cde891',
    'mapmechanicslib.galaxy': 'd49dbde21198963f953efa16c8d8bb6b035d2d8bd8f0d41b5989fecbb4e35b1f',
    'mapmechanicslib_h.galaxy': 'cef6f04b1723e88bfb33b8a04584798276fea30f9920d1bd21055646e2bb52da',
    'nativelib.galaxy': 'c7df2bc2fc3b43acffcc54f37a605af646e5dfedbdcb383a54ddc3bc06ebf876',
    'nativelib_h.galaxy': '0e1db3fa2911e37ea672d10da16350983d6190cfc37153e63fa4b8fa3a46a48e',
    'natives.galaxy': 'a3187849bb3c08abd0078e0ff309c8495a296e965181d4ac54692662d29892e3',
    'soundlib.galaxy': 'd59cddc1401cb067ed269e8c9f86fd0dd0e9ddb9309b0b6b505a643bddeb671e',
    'soundlib_h.galaxy': '87c20d5d7036a276e2bdf693b420cb83efcfd12c7aae0495bfbba47b3e357c54',
    'startingexperiencelib.galaxy': 'aac2c9c8e4a08bd0e0aa37f4c995b4b6872371bb40bb8ea71959d247f3acd662',
    'startingexperiencelib_h.galaxy': 'd255a1ea029889e0a8ef41aa36fb4011a8085485d785833970a3225a24ae1487',
    'supportlib.galaxy': 'b7578aac7284cbc6bed62b2b4fde267615f99bc0e3703fce31a32d5835a55a80',
    'supportlib_h.galaxy': '6774919a65998241169d06cdab69e0f4b1b973a591f038d6e76f190f362d5936',
    'uilib.galaxy': 'a5ddbe757a93d0019d6d17b430a5b8bf51e2e99783574e0a82a3f04e3bcd5309',
    'uilib_h.galaxy': '1ae915bb1bea7d0f6572ffca50bfe57827356ff72dfea7e9519d8ea97c441492',
}
HIDERS = ('c_unitStateHidden', 'libNtve_gf_ShowHideUnit', 'libNtve_gf_ReplaceUnit')
ALLOWED = {('nativelib.galaxy', 'libNtve_gf_ShowHideUnit', 'c_unitStateHidden'),
           ('nativelib.galaxy', 'libNtve_gf_UnitIsHidden', 'c_unitStateHidden'),
           ('nativelib.galaxy', 'libNtve_gf_ReplaceUnit', 'libNtve_gf_ShowHideUnit')}
HEADER = re.compile(r'^(?:static\s+|native\s+)*[A-Za-z_][\w<>\[\]]*\s+([A-Za-z_]\w*)\s*\(([^;{]*)\)\s*(;|\{)?\s*$')


class Image:
    def __init__(self, pe, text):
        self.pe, self.text = pe, text
        nt = struct.unpack_from('<I', pe, 0x3C)[0]
        count, optional = struct.unpack_from('<HH', pe, nt + 6)[0], struct.unpack_from('<H', pe, nt + 20)[0]
        self.sections = [struct.unpack_from('<8sIIII', pe, nt + 24 + optional + 40 * i) for i in range(count)]

    def data(self, rva, size):
        for _, vsize, va, rsize, raw in self.sections:
            if va <= rva and rva + size <= va + max(vsize, rsize):
                return self.pe[raw + rva - va:raw + rva - va + size]
        raise ValueError('RVA outside the image')

    def code(self, rva, size):
        check(TEXT_RVA <= rva and rva + size - TEXT_RVA <= len(self.text), 'Code outside the static text')
        return self.text[rva - TEXT_RVA:rva - TEXT_RVA + size]

    def target(self, site):
        opcode = self.code(site, 1)[0]
        check(opcode in (0xE8, 0xE9), 'Expected a rel32 call or jump')
        return site + 5 + struct.unpack('<i', self.code(site + 1, 4))[0]

    def lea(self, site):
        raw = self.code(site, 7)
        check(raw[0] in (0x48, 0x4C) and raw[1] == 0x8D and raw[2] & 0xC7 == 0x05, 'Expected a RIP-relative LEA')
        return site + 7 + struct.unpack_from('<i', raw, 3)[0]

    def cstring(self, rva, limit=64):
        raw = self.data(rva, limit)
        return raw[:raw.index(b'\0')].decode('ascii')

    def view(self, rva):
        pointer, length = struct.unpack('<QQ', self.data(rva, 16))
        return self.data(pointer - IMAGE_BASE, length).decode('ascii')

    def rel32_sites(self, destination):
        sites = {}
        for match in re.finditer(rb'[\xe8\xe9]', self.text[:-4]):
            site = match.start() + TEXT_RVA
            if site + 5 + struct.unpack_from('<i', self.text, match.end())[0] == destination:
                sites[site] = 'jmp' if self.text[match.start()] == 0xE9 else 'call'
        return sites


def native(image):
    for name, (start, end, digest) in WINDOWS.items():
        check(hashlib.sha256(image.code(start, end - start)).hexdigest() == digest, 'Code window differs: ' + name)
    for site, destination in CALLS.items():
        check(image.target(site) == destination, f'Unexpected call target at {site:#x}')
    check(image.rel32_sites(HIDE) == HIDE_CALLERS and image.rel32_sites(UNHIDE) == UNHIDE_CALLERS,
          'The direct hide or unhide callers differ')
    # Hidden is constant 10 and its UnitSetState case is index 2 of the state-8 table.
    check(image.cstring(image.lea(0xaf1391)) == 'c_unitStateHidden' and image.code(0xaf138c, 5) == bytes.fromhex('ba11000000')
          and image.code(0xaf1398, 4) == bytes.fromhex('448d42f9'), 'Unexpected Hidden constant registration')
    check(struct.unpack('<I', image.code(0x2057ab8 + 4 * (10 - 8), 4))[0] == 0x2057867, 'Unexpected Hidden case')
    check(image.cstring(image.lea(0x237063)) == 'UnitSetState', 'Unexpected native name')
    entry = image.lea(0x23706f)
    index, rest = divmod(entry - 0x4120B50, 24)
    check(not rest and index == 1501 and struct.unpack('<I', image.code(0x200ACCC + 4 * index, 4))[0] == 0x2005424,
          'Unexpected UnitSetState registration')
    # Placement flag names; the parser loops over 14 views and returns the matching index.
    names = [image.view(0x2F709D0 + 16 * i) for i in range(14)]
    check(image.lea(0xa2a020) == 0x2F709D0 and names[4] == 'UnitHidden' and names[5] == 'ForcePlacement',
          'Unexpected placement flag table')
    return dict(code_windows=len(WINDOWS), call_edges=len(CALLS), hide_callers=len(HIDE_CALLERS),
                unhide_callers=len(UNHIDE_CALLERS), hidden_state=10, unitsetstate_native_index=index,
                placement_flags=names)


def functions(source):
    """Map each line to the enclosing top-level function name (None outside bodies)."""
    owner, current, depth = [], None, 0
    for line in source.splitlines():
        header = HEADER.match(line) if depth == 0 else None
        if header and header.group(3) != ';':
            current = header.group(1)
        depth += line.count('{') - line.count('}')
        owner.append(current if depth > 0 or (header and header.group(3) == '{') else None)
        if depth == 0:
            current = None
    return owner


def script_uses(name, source):
    """Return (enclosing function, hide-capable identifier, line) for every non-definition use."""
    owners = functions(source)
    uses = []
    for number, line in enumerate(source.splitlines()):
        code = line.split('//', 1)[0]
        for ident in HIDERS:
            for match in re.finditer(r'\b' + ident + r'\b', code):
                header = HEADER.match(line)
                if header and header.group(1) == ident:
                    continue  # the definition or declaration itself
                uses.append((owners[number], ident, number + 1))
        for match in re.finditer(r'\bUnitSetState\s*\(([^,]*),\s*([^,\)]*)', code):
            check(match.group(2).strip().startswith('c_unitState'), f'{name}:{number + 1}: variable UnitSetState state')
    return uses


def scripts(library_dir, maps):
    sources = {}
    for name, digest in LIBRARIES.items():
        sources[name] = pinned(library_dir / name, digest).decode('utf-8-sig')
    for label, raw in maps.items():
        sources['MapScript.galaxy@' + label] = raw.decode('utf-8-sig')
    found = []
    for name, source in sources.items():
        for owner, ident, line in script_uses(name, source):
            row = (name, owner, ident)
            check(row in ALLOWED, f'Reachable hide use {name}:{line} in {owner}')
            found.append(row)
    callers = [r for r in found if r[2] == 'libNtve_gf_ReplaceUnit']
    check(not callers, 'libNtve_gf_ReplaceUnit is called')
    return dict(scripts=len(sources), allowed_uses=sorted({'/'.join(map(str, r)) for r in found}))


def map_objects(map_paths):
    members = {}
    objects = None
    for label, path in map_paths.items():
        pinned(path, MAPS[label])
        with closing(MPQArchive(path)) as archive:
            members[label] = read_member(archive, 'MapScript.galaxy')
            current = read_member(archive, 'Objects')
        check(hashlib.sha256(current).hexdigest() == OBJECTS, 'Unexpected placement member in ' + label)
        objects = current
    units = [n for n in ET.fromstring(objects) if n.tag == 'ObjectUnit']
    flags = {(c.get('Index'), c.get('Value')) for n in units for c in n if c.tag == 'Flag'}
    check(len(units) == 165 and flags == {('ForcePlacement', '1')}, 'Unexpected placement flags')
    return members, dict(object_units=len(units), flags=sorted('='.join(f) for f in flags), unit_hidden=0)


def ledger(rows):
    check(len(rows) == 172, 'Opening rows missing')
    out = []
    for slot, row in enumerate(rows):
        mask = int.from_bytes(bytes.fromhex(row['mask']), 'little')
        value = int.from_bytes(bytes.fromhex(row['value']), 'little')
        check(row['slot'] == slot and not mask & BIT and not value & BIT, 'Bit 31 already set or known')
        expected = 95 if slot in FOOTPRINT_SLOTS else 94
        check(row['known_bits'] == mask.bit_count() == expected, 'Unexpected baseline known bits')
        new = mask | BIT
        out.append(dict(row, mask=new.to_bytes(12, 'little').hex(), known_bits=new.bit_count()))
    return out


def generate(exe, static_text, library_dir, gateorder, candidate, before, output=None):
    image = Image(pinned(exe, PE[1]), pinned(static_text, TEXT[1]))
    check(len(image.pe) == PE[0] and len(image.text) == TEXT[0], 'Unexpected input length')
    result = dict(native=native(image))
    maps, result['placements'] = map_objects({'GateOrder': gateorder, 'SeasonedMarksman': candidate})
    result['scripts'] = scripts(library_dir, maps)
    old = json.loads(pinned(before, BEFORE))
    new = ledger(old)
    known = [r['known_bits'] for r in new]
    result['ledger'] = dict(rows=len(new), known_96=known.count(96), known_95=known.count(95),
                            prior_known_bits=sum(r['known_bits'] for r in old), known_bits=sum(known),
                            bit31_value=0, parent_sha256=BEFORE)
    if output:
        raw = json.dumps(new, separators=(',', ':')).encode('ascii')
        with output.open('xb') as stream:
            stream.write(raw)
        result['ledger']['private_sha256'] = hashlib.sha256(raw).hexdigest()
    result['remaining_conditions'] = [
        'no counter hide from the order or effect paths at 0xbb8788, 0xbcbbcf or 0xbd350c before loop 64',
        'no source-2 hide from the registered handler path at 0xc4ed78 before loop 64',
        'no unmodeled native caller outside the whole-text rel32 scan (indirect dispatch excluded)']
    result['first_sync_value_known'] = False
    return result


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__.split('\n\n')[0])
    for name in ('exe', 'static_text', 'library_dir', 'gateorder', 'candidate', 'before'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--private-output', dest='output', type=Path)
    print(json.dumps(generate(**vars(parser.parse_args())), indent=2))
