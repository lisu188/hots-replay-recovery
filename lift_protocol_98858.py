"""Verify the current replay schema against the original client used to derive the offline codecs."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import struct

from lift_protocol_98785 import Image, OLD_PE, SPEC, check, measure, pinned


BUILD = 98858
ROOT = "38e51a5494abb1b49d61d36343cf9ec3"
PE = (53588176, "979c24d87e60a40c36d540bbe39a926bfa55497ffc3dd6ef1bf5991b70fbf3e1")
STRINGS = (
    (0x27CA200, "PushCamera"), (0x27CA210, "GripWorld"),
    (0x27CA258, "PushCamera"), (0x27CA268, "GripWorld"),
    (0x27CA278, "typeName"), (0x27CA288, "name"), (0x27CA298, "length"), (0x27CA2A8, "exists"),
    (0x27CB0F0, "PushCamera"), (0x27CB100, "GripWorld"),
)


def relocated_slots(image, slots):
    """Find the specified pointer cells in the PE32+ base relocation directory."""
    nt, = struct.unpack_from("<I", image.raw, 60)
    address, size = struct.unpack_from("<II", image.raw, nt+24+112+5*8)
    table = image.read(address, size)
    cursor = 0
    found = set()
    while cursor < len(table):
        page, length = struct.unpack_from("<II", table, cursor)
        check(length >= 8 and length % 2 == 0 and cursor+length <= len(table), "Malformed relocation block")
        for (entry,) in struct.iter_unpack("<H", table[cursor+8:cursor+length]):
            cell = page+(entry & 4095)
            if entry >> 12 == 10 and cell in slots:
                check(cell not in found, "Repeated relocated pointer")
                found.add(cell)
        cursor += length
    check(found == slots, "Absent PE relocation for a claimed string pointer")
    return sorted(map(hex, found))


def verify(prior, target):
    old, new = pinned(prior, OLD_PE), pinned(target, PE)
    spec = replace(SPEC, new_version="2.57.1.98858")
    result = measure(old, new, spec, string_slots=STRINGS)
    delta = result["protocol_program"]["rva_delta"]
    slots = {rva for rva, _ in STRINGS}
    result["string_slot_relocations"] = {
        "old": relocated_slots(Image(old), slots),
        "new": relocated_slots(Image(new), {rva+delta for rva in slots}),
    }
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("prior", type=Path)
    cli.add_argument("target", type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2))
