"""Compare the three original PE layouts and the existing 98348 dispatch reference."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from dispatch_layout_98785 import OLD_CONTEXT, OLD_TABLE, SITES, check_table, fingerprints, locate_unique
from lift_protocol_98785 import Image, NEW_PE, OLD_PE, check, pinned
from verify_dispatch_admission import native
from verify_sync_vector_source import verify as verify_reference


LATEST = (53588176, "979c24d87e60a40c36d540bbe39a926bfa55497ffc3dd6ef1bf5991b70fbf3e1")
ROLES = ("build_vector", "dispatch_crc", "frame_accumulator", "sync_record_producer")
TEXT = (36581376, "3ef739d3cda2f8c592fcbeb3a2fdb690224458c13916f1abc8d525191a32df83")


def verify(old_pe, prior_pe, latest_pe, static_text):
    files = [pinned(path, pin) for path, pin in zip((old_pe, prior_pe, latest_pe), (OLD_PE, NEW_PE, LATEST), strict=True)]
    images = [Image(data) for data in files]
    check(all(image.base == 0x140000000 for image in images), "Unexpected PE bases")
    verify_reference(old_pe, static_text)
    native(files[0], pinned(static_text, TEXT))
    old_to_prior = fingerprints(old_pe, prior_pe)
    prior_to_latest = fingerprints(prior_pe, latest_pe, NEW_PE, LATEST)
    old_to_latest = fingerprints(old_pe, latest_pe, OLD_PE, LATEST)

    def trace(address):
        middle = old_to_prior(address)[0]
        latest, description = prior_to_latest(middle)
        direct, cross = old_to_latest(address)
        check(direct == latest and cross["current_span"] == description["current_span"], "Mapping paths differ")
        return middle, latest, description

    sites = {}
    unresolved = {}
    for role, address in SITES.items():
        try:
            sites[role] = trace(address)[2]
        except ValueError as exc:
            unresolved[role] = str(exc)
    old, prior, latest = images
    pointer_rows = [struct.unpack("<7Q", old.read(OLD_CONTEXT, 56))]
    mapped = [trace(pointer-old.base) for pointer in pointer_rows[0]]
    for stage in range(2):
        pointer_rows.append(tuple(row[stage]+old.base for row in mapped))
    contexts = [locate_unique(file, image, struct.pack("<7Q", *pointers), ".rdata")
                for file, image, pointers in zip(files, images, pointer_rows, strict=True)]
    check(contexts[0] == OLD_CONTEXT, "Unexpected 98348 context")
    getter = trace(SITES["user_map_getter"])
    for image, ctx, expected in zip(images, contexts, (SITES["user_map_getter"], *getter[:2]), strict=True):
        check(struct.unpack("<Q", image.read(ctx+0x110, 8))[0] == image.base + expected, "Getter differs")

    table = old.read(OLD_TABLE, 4096)
    left = old.read(OLD_TABLE-32, 4128)
    def relative_suffix(image, table_rva):
        words = struct.unpack("<8Q", image.read(table_rva+4096, 64))
        return tuple(v-image.base-table_rva if v else None for v in words)
    right = relative_suffix(old, OLD_TABLE)
    check(right[:2] == (None, None) and all(v > 4096 for v in right[2:]), "Unexpected prior pointers")
    locations = []
    for file, image in zip(files, images, strict=True):
        start = locate_unique(file, image, left, ".rdata") + 32
        matches = []
        at = file.find(table)
        while at >= 0:
            section, rva = image.rva_of(at, 4096)
            if section == ".rdata" and relative_suffix(image, rva) == right:
                matches.append(rva)
            at = file.find(table, at+1)
        check(matches == [start], "Independent CRC anchors disagree")
        for offset in right[2:]:
            check(image.read(start+offset, 24) == old.read(OLD_TABLE+offset, 24), "Right pointer referent differs")
        check_table(image.read(start, 4096))
        locations.append(start)
    nt = struct.unpack_from("<I", files[-1], 60)[0]
    pdata, size = struct.unpack_from("<2I", files[-1], nt + 24 + 136)
    rows = list(struct.iter_unpack("<III", latest.read(pdata, size)))
    row_sites = {}
    for role in ROLES:
        if role in sites:
            start, end = [int(x, 16) for x in sites[role]["current_span"]]
            i, = [i for i, row in enumerate(rows) if row[:2] == (start, end)]
            row_sites[role] = hex(pdata + 12*i)
    return dict(build_order=[98348, 98785, 98858], original_sha256=[OLD_PE[1], NEW_PE[1], LATEST[1]],
                verified_98348_static_text_sha256=TEXT[1], sites=sites, unresolved=unresolved,
                crc_table=dict(rvas=list(map(hex, locations)), current=hex(locations[-1]), words=1024,
                               sha256=sha256(table).hexdigest(), copies=[raw.count(table) for raw in files],
                               right_pointer_relative_offsets=right[2:]),
                context_table=dict(rvas=list(map(hex, contexts)), current=hex(contexts[-1]),
                                   prefix_pointers=[hex(p-latest.base) for p in pointer_rows[-1]],
                                   at_plus_110=hex(getter[1])),
                current_exception_rows=row_sites, current_instruction_identity_verified=False,
                verified_target_sync_records=0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("old_pe", "prior_pe", "latest_pe", "static_text"):
        cli.add_argument(arg, type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2))
