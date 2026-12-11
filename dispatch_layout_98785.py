"""Verify the current CRC lookup data and locate the first-sync routines by PE metadata."""
import argparse
from bisect import bisect_right
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import struct
from zlib import crc32

from check_dispatch_inputs import advance
from first_sync_dispatch_98785 import participants, summarize_rows, trace
from lift_protocol_98785 import Image, NEW_PE, OLD_PE, pinned
from literal_inputs_98785 import check
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from pool_unwind_98785 import load
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from verify_dispatch_admission import native
from verify_sync_vector_source import verify as verify_prior_vector


OLD_CONTEXT = 0x27BC518
OLD_TABLE = 0x2648210
SITES = {
    "initial_seed": 0x13239E4, "user_map_getter": 0x1327810,
    "user_map_initialization": 0x133BEE0, "dispatch_crc": 0x132E350,
    "frame_update_call": 0x132DDA4, "record_call": 0x132DDAE,
    "frame_accumulator": 0x132F610, "sync_record_producer": 0x132FCF0,
    "serialize_payload": 0x13551D0, "finalize_payload": 0x1352000,
    "resize_vector": 0x97D870, "build_vector": 0x9707A0,
    "fill_mode_zero": 0x987D10, "fetch_vector": 0x986F20, "vector_entry": 0x977E40,
}


def locate_unique(raw, image, data, section):
    offset = raw.find(data)
    check(offset >= 0 and raw.find(data, offset + 1) < 0, "Ambiguous or missing data anchor")
    name, rva = image.rva_of(offset, len(data))
    check(name == section, "Anchor in unexpected section")
    return rva


def fingerprints(old_path, new_path, old_pin=OLD_PE, new_pin=NEW_PE):
    old, before, _ = load(old_path, old_pin)
    new, after, _ = load(new_path, new_pin)
    left = list(map(before, old))
    right = list(map(after, new))
    starts = [row[0] for row in old]
    neighbors = {}
    for j in range(2, len(new) - 2):
        neighbors.setdefault(tuple(right[j-2:j+3]), []).append(j)

    def candidate(address):
        i = bisect_right(starts, address) - 1
        check(2 <= i < len(old) - 2, "Old address outside comparable region")
        window = tuple(left[i-2:i+3])
        indices = neighbors.get(window, [])
        check(len(indices) == 1, "Ambiguous five-entry unwind neighborhood")
        j, = indices
        old_start, old_end, _ = old[i]
        start, end, _ = new[j]
        in_gap = address >= old_end
        if in_gap:
            check(old[i+1][0] - old_end == new[j+1][0] - end, "Unwind gap length changed")
        return start + address - old_start, {
            "old_rva": hex(address), "current_candidate": hex(start + address - old_start),
            "location": "following_gap" if in_gap else "unwind_span",
            "prior_span": [hex(old_start), hex(old_end)], "current_span": [hex(start), hex(end)],
            "neighboring_lengths": [length for length, _ in window],
        }
    return candidate


def check_table(raw):
    words = struct.unpack("<1024I", raw)
    def byte_step(value):
        for _ in range(8):
            value = (value >> 1) ^ (0xEDB88320 if value & 1 else 0)
        return value
    expected = list(map(byte_step, range(256)))
    for _ in range(3):
        expected.extend(map(byte_step, expected[-256:]))
    check(list(words) == expected, "Nonstandard slicing-by-four table")
    return words


def verify(old_pe, current_pe, prior_text, original, game):
    old_raw, new_raw = pinned(old_pe, OLD_PE), pinned(current_pe, NEW_PE)
    pinned(original, (635140, SOURCE))
    old, new = Image(old_raw), Image(new_raw)
    check(old.base == new.base == 0x140000000, "Unexpected image base")
    prior = verify_prior_vector(old_pe, prior_text)
    native(old_raw, pinned(prior_text, (36581376, prior["static_text_sha256"])))
    candidate = fingerprints(old_pe, current_pe)
    sites = {name: candidate(rva)[1] for name, rva in SITES.items()}
    # Find the context table by seven independently matched targets, without assuming its delta.
    prefix = struct.unpack("<7Q", old.read(OLD_CONTEXT, 56))
    current_prefix = struct.pack("<7Q", *(candidate(value-old.base)[0]+new.base for value in prefix))
    check(locate_unique(old_raw, old, old.read(OLD_CONTEXT, 56), ".rdata") == OLD_CONTEXT,
          "Prior context table lost its unique anchor")
    new_context = locate_unique(new_raw, new, current_prefix, ".rdata")
    getter, = struct.unpack("<Q", new.read(new_context+0x110, 8))
    check(getter-new.base == candidate(SITES["user_map_getter"])[0], "Context getter disagrees with unwind gap")
    table = old.read(OLD_TABLE, 4096)
    # Three tables contain identical CRC words. Independent flanking anchors distinguish this copy.
    before = old.read(OLD_TABLE - 32, len(table) + 32)
    after = old.read(OLD_TABLE, len(table) + 32)
    current_sites = []
    for raw, image in ((old_raw, old), (new_raw, new)):
        from_left = locate_unique(raw, image, before, ".rdata") + 32
        from_right = locate_unique(raw, image, after, ".rdata")
        check(from_left == from_right, "CRC flanking anchors disagree")
        current_sites.append(from_left)
    prior_table, new_table = current_sites
    check(prior_table == OLD_TABLE, "Old table identity differs")
    words = check_table(new.read(new_table, 4096))
    with closing(MPQArchive(original)) as archive:
        _, roster, observers = participants(archive, load_protocol(41810))
    check(not observers and len(roster) == 10, "Unexpected starting roster")
    stream = game.read_bytes()
    rows, width = summarize_rows(stream, target_protocol(), "target")
    digest = sha256(stream[:width]).hexdigest()
    check(len(rows) == 30 and width == 671 and digest == "314387499174606f72cff46774abec3b634c1f09baf8f562c0c30db241f55e92",
          "Different opening game stream")
    running = 0xffffffff
    for tick, _, user, body in rows:
        running = advance(running, tick, 16 if user == 16 else roster[user], crc32(body), words)
    expected_trace = trace(rows, roster)
    check(running == expected_trace["raw32"] == 0xc0697f65, "Opening CRC disagreement")
    return dict(prior={"bytes": OLD_PE[0], "sha256": OLD_PE[1]}, target={"bytes": NEW_PE[0], "sha256": NEW_PE[1]},
                prior_text_sha256=prior["static_text_sha256"], sites=sites,
                context_table={"prior": hex(OLD_CONTEXT), "current": hex(new_context),
                               "prefix_pointers": [hex(a-new.base) for a in struct.unpack("<7Q", current_prefix)],
                               "at_plus_110": hex(getter-new.base)},
                crc_table={"prior": hex(OLD_TABLE), "current": hex(new_table), "words": len(words),
                           "bytes": len(table), "sha256": sha256(table).hexdigest(),
                           "equal_copies_prior_current": [old_raw.count(table), new_raw.count(table)],
                           "left_anchor_sha256": sha256(before).hexdigest(), "right_anchor_sha256": sha256(after).hexdigest()},
                source_sha256=SOURCE, target_opening_sha256=digest, frame_count=len(rows),
                nine_byte_sequence_sha256=expected_trace["sha256"], conditional_command_crc=hex(running),
                current_instruction_identity_verified=False, verified_target_sync_records=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("old_pe", "current_pe", "prior_text", "original", "game"):
        parser.add_argument(key, type=Path)
    print(json.dumps(verify(**vars(parser.parse_args())), indent=2))
