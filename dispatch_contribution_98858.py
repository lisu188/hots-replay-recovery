"""Reproduce the conditional command contribution at loop 64 and check native evidence."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import struct
from zlib import crc32

from check_dispatch_inputs import advance
from dispatch_layout_98785 import OLD_TABLE, SITES, check_table
from dispatch_layout_98858 import LATEST, TEXT
from first_sync_dispatch_98785 import participants, summarize_rows, trace
from lift_protocol_98785 import Image, OLD_PE, check, pinned
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from verify_dispatch_admission import native
from verify_sync_history_cadence import native as verify_history


OPENING = (671, "438cba8bf1d5ab43c2486f7858e300125fc1a2008902976be4bdbef29f2a390a")
MASK = 0xffffffff
# Compare old verified windows with stored bytes at the metadata-derived current addresses.
SIZES = dict(initial_seed=11, user_map_getter=8, dispatch_crc=204, frame_update_call=5, record_call=5,
             frame_accumulator=706, sync_record_producer=382)


def verify(old_pe, current_pe, old_text, layout, source, opening):
    old, current, code = pinned(old_pe, OLD_PE), pinned(current_pe, LATEST), pinned(old_text, TEXT)
    pinned(source, (635140, SOURCE))
    prefix = pinned(opening, OPENING)
    native(old, code)
    verify_history(old_pe, old_text)
    positions = json.loads(layout.read_bytes())
    check(positions["original_sha256"][0] == OLD_PE[1] and positions["original_sha256"][2] == LATEST[1],
          "Unexpected layout pins")
    image = Image(current)
    old_bytes = Image(old).read(OLD_TABLE, 4096)
    table_rva = int(positions["crc_table"]["current"], 16)
    current_table = image.read(table_rva, 4096)
    check(current_table == old_bytes, "Actual lookup tables differ")
    words = check_table(current_table)
    window_results = {}
    for role, size in SIZES.items():
        old_rva = SITES[role]
        at = int(positions["sites"][role]["current_candidate"], 16)
        reference = code[old_rva-0xba000:old_rva-0xba000+size]
        stored = image.read(at, size)
        window_results[role] = dict(prior_rva=hex(old_rva), candidate_rva=hex(at), bytes=size,
                                    old_reference_sha256=sha256(reference).hexdigest(),
                                    current_stored_sha256=sha256(stored).hexdigest(),
                                    equal_byte_positions=sum(a == b for a,b in zip(reference, stored, strict=True)))
    # Test all 104 independent bit positions (32 state, 72 data), the zero origin and one mixed case.
    cases = [(0, bytes(9)), (0x12345678, bytes.fromhex("7856341209aabbccdd"))]
    cases.extend((1 << bit, bytes(9)) for bit in range(32))
    cases.extend((0, (1 << bit).to_bytes(9, "little")) for bit in range(72))
    for seed, frame in cases:
        tick, mapped, body_crc = struct.unpack("<IBI", frame)
        check(advance(seed, tick, mapped, body_crc, words) == crc32(frame, seed ^ MASK) ^ MASK,
              "Nine-byte model disagrees")
    with closing(MPQArchive(source)) as arc:
        _, roster, observers = participants(arc, load_protocol(41810))
    check(roster == {u:u+1 for u in range(10)} and not observers, "TEN roster differs")
    rows, extent = summarize_rows(prefix, target_protocol(), "target")
    check((len(rows), extent, rows[-1][0]) == (30, len(prefix), 64), "Opening frame boundary differs")
    state = MASK
    states = []
    for tick, _, user, body in rows:
        state = advance(state, tick, 16 if user == 16 else roster[user], crc32(body), words)
        states.append(state)
    independent = trace(rows, roster)
    check(states[0] == 0x79167cd3 and state == independent["raw32"], "Opening trace differs")
    return dict(build=98858, original_sha256=SOURCE, source_pe_sha256=OLD_PE[1], current_pe_sha256=LATEST[1],
                old_reference_sha256=TEXT[1], current_table_sha256=sha256(current_table).hexdigest(),
                code_windows=window_results, nine_byte_model_test_cases=len(cases), opening_bytes=extent,
                opening_sha256=OPENING[1], physical_inputs=len(rows), nine_byte_frames_sha256=independent["sha256"],
                nine_byte_stream_length=independent["bytes"], conditional_raw_command_crc=hex(state),
                first_conditional_raw_command_crc=hex(states[0]), current_instruction_identity_verified=False,
                verified_target_sync_records=0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("old_pe", "current_pe", "old_text", "layout", "source", "opening"):
        cli.add_argument(arg, type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2))
