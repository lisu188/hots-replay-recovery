"""Locate the command listener in pinned client builds using PE data and unwind tables."""
import argparse
from bisect import bisect_right
from hashlib import sha256
from pathlib import Path
import json
import struct

from pool_unwind_98785 import OLD, NEW, load
from verify_command_manager import verify as verify_old


ROOT = 0x2F73050
VTABLE = 0x26EC238
ROLES = {
    "command_issue": 0xB60920,
    "update_point": 0xB60A80,
    "update_unit": 0xB60B30,
    "update_manager": 0xB60C00,
    "sequence_copy": 0x202A897,
    "find_or_create": 0x2031640,
    "lookup_leaf": 0x2031BF0,
    "manager_producer": 0x6D45AB,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inspect_image(path, pin):
    rows, descriptor, read = load(path, pin)
    pe = path.read_bytes()
    require((len(pe), sha256(pe).hexdigest()) == pin, "PE changed during comparison")
    optional = struct.unpack_from("<I", pe, 60)[0] + 24
    image = struct.unpack_from("<Q", pe, optional + 24)[0]
    table_rva = struct.unpack("<Q", read(ROOT, 8))[0] - image
    require(table_rva == VTABLE, "Listener points outside its established table")
    pointers = struct.unpack("<4Q", read(table_rva, 32))
    require(pe.count(struct.pack("<Q", image + table_rva)) == 1, "Ambiguous listener object")
    require(pe.count(struct.pack("<3Q", *pointers[:3])) == 1, "Ambiguous table prefix")
    rvas = [value - image for value in pointers]
    lengths = {start: end - start for start, end, _ in rows}
    require(all(rva in lengths for rva in rvas[:3]), "Listener table prefix lacks runtime function entries")
    reloc_rva, size = struct.unpack_from("<II", pe, optional + 112 + 5 * 8)
    reloc = read(reloc_rva, size) if size else b""
    offsets = set()
    cursor = 0
    while cursor < len(reloc):
        page, block = struct.unpack_from("<II", reloc, cursor)
        require(block >= 8 and block % 2 == 0 and cursor + block <= len(reloc), "Invalid relocation block")
        for (entry,) in struct.iter_unpack("<H", reloc[cursor + 8:cursor + block]):
            if entry >> 12 == 10:
                offsets.add(page + (entry & 0xFFF))
        cursor += block
    cells = [ROOT, *(table_rva + i * 8 for i in range(4))]
    meta = dict(bytes=pin[0], sha256=pin[1], image_base=hex(image), listener_data_rva=hex(ROOT),
                table_rva=hex(table_rva), adjacent_pointer_rvas=list(map(hex, rvas)),
                callback_rva=hex(rvas[1]), callback_span=lengths[rvas[1]],
                relocated_pointer_cells=[hex(cell) for cell in cells if cell in offsets])
    return meta, rows, list(map(descriptor, rows))


def match_sites(left, right, descriptors, current):
    starts = [row[0] for row in left]
    radius = 3
    roles = {}
    for role, src in ROLES.items():
        i = bisect_right(starts, src) - 1
        inside = src < left[i][1]
        signature = descriptors[i-radius:i+radius+1]
        hits = [j for j in range(radius, len(right)-radius) if current[j] == signature[radius]
                and current[j-radius:j+radius+1] == signature]
        candidates = []
        for j in hits:
            if inside:
                candidates.append(right[j][0] + src - left[i][0])
            elif left[i+1][0] - left[i][1] == right[j+1][0] - right[j][1]:
                candidates.append(right[j][1] + src - left[i][1])
        roles[role] = dict(prior_rva=hex(src), anchor="function" if inside else "gap_after_function",
                           matching_neighborhoods=len(hits), candidates=list(map(hex, candidates)))
    return roles


def compare(prior, target, prior_text):
    old_semantics = verify_old(prior, prior_text)
    before, left, descriptors = inspect_image(prior, OLD)
    after, right, current = inspect_image(target, NEW)
    require(before["callback_rva"] == old_semantics["listener"], "Older callback identity differs")
    roles = match_sites(left, right, descriptors, current)
    return dict(prior=before, target=after, prior_text_sha256=old_semantics["static_text_sha256"],
                candidate_sites=roles, target_handler_instructions_verified=False,
                target_manager_state_transitions_verified=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("prior", "target", "prior_text"):
        cli.add_argument(key, type=Path)
    print(json.dumps(compare(**vars(cli.parse_args())), indent=2))
