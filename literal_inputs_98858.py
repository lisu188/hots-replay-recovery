"""Reconstruct source-bound TEN inputs using the 98858 grammar and physical Dragon Shire witnesses."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from first_sync_game import sound_key
from full_camera_inputs import GATE_MAP, MAP, map_geometry, signature
from lift_protocol_98858 import BUILD, ROOT, verify as verify_schema
from literal_inputs_98785 import (
    BASE_COUNTS, DRAGON_PACKAGE, DST_SCHEMA, SOURCE, SOURCE_GAME_SHA256, SRC_SCHEMA, check, digest,
    iter_game_events, load_protocol, named_encode, native_encode, native_row, pinned,
    read_case, scan, target_protocol,
)
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import EXPECTED
from well_resources_98785 import WELLS


def map_members(gate, wells):
    pinned(gate, 2149576, GATE_MAP)
    pinned(wells, 2240899, WELLS)
    with closing(MPQArchive(gate)) as original, closing(MPQArchive(wells)) as candidate:
        result = {}
        for name in ("MapInfo", "Objects", "t3Terrain.xml"):
            data = read_member(original, name)
            check(read_member(candidate, name) == data, "Map geometry changed at " + name)
            result[name] = digest(data)
    return result


def witness(path, fingerprint, size, target, original_descriptor, dimensions):
    data, _, dims, package = read_case(path, fingerprint, size, BUILD, target)
    with closing(MPQArchive(path)) as arc:
        header = target.decode_replay_header(arc.header["user_data_header"]["content"])
        check(header["m_ngdpRootKey"]["m_data"].hex() == ROOT, "Wrong content root")
    check(dims == dimensions and package == DRAGON_PACKAGE, "Different Dragon Shire reference")
    count = Counter()
    descriptors = []
    previous = offset = 0
    for row in target.decode_replay_game_events(data):
        size_bytes, bits = divmod(row["_bits"], 8)
        tick, kind = row["_gameloop"], row["_eventid"]
        end = offset + size_bytes
        check(not bits and size_bytes and end <= len(data) and tick >= previous, "Bad frame boundary")
        if kind in BASE_COUNTS or (kind == 56 and tick == 0):
            frame = data[offset:end]
            check(native_encode([native_row(row, previous, target)]) == frame, "Native target frame differs")
            if kind == 7:
                check(row["m_buildNum"] == row["m_baseBuildNum"] == BUILD, "Unbound client options")
            if kind == 56:
                descriptors.append(sound_key(row))
            count[kind] += 1
        previous, offset = tick, end
    check(offset == len(data), "Incomplete reference scan")
    return dict(sha256=fingerprint, package=package, input_classes=dict(count),
                matching_descriptors=sum(value == original_descriptor for value in descriptors),
                descriptors=len(descriptors))


def generate(source, gate, wells, controls, old_exe, target_exe, output):
    check(not output.exists(), "Use a fresh destination")
    schema = verify_schema(old_exe, target_exe)
    old, target = load_protocol(41810), target_protocol()
    check(old.recovery_schema_sha256 == SRC_SCHEMA and target.recovery_schema_sha256 == DST_SCHEMA
          and signature(old) == signature(target), "Wrong camera codecs")
    geometry = map_members(gate, wells)
    raw, users, dimensions, package = read_case(source, SOURCE, 635140, 41810, old)
    check(digest(raw) == SOURCE_GAME_SHA256 and package == MAP and
          dimensions == map_geometry(gate, 41810)[:2], "Wrong original or geometry")
    original, sounds, source_info = scan(raw, old, target, 41810, users, dimensions)
    check(len(sounds) == 10 and len(set(sounds)) == 1, "Mixed original descriptors")
    refs = [witness(controls / (h + ".private.StormReplay"), h, size, target, sounds[0], dimensions)
            for h, size in sorted(EXPECTED.items())]
    check(len({ref["package"] for ref in refs}) == 1, "Reference maps differ")
    supported = {kind for ref in refs for kind in ref["input_classes"]}
    if not any(r["matching_descriptors"] == r["descriptors"] == 10 for r in refs):
        supported.discard(56)
    rows = []
    ledger = []
    for ordinal, row in original:
        kind = row["_eventid"]
        if kind not in supported:
            continue
        if kind == 7:
            row = {**row, "m_buildNum": BUILD, "m_baseBuildNum": BUILD}
        rows.append(row)
        ledger.append([ordinal, row["_gameloop"], kind])
    wire = named_encode(rows, target)
    independently_decoded = iter_game_events(wire)
    previous = 0
    for expected, named, native in zip(rows, target.decode_replay_game_events(wire), independently_decoded, strict=True):
        check({k:v for k,v in expected.items() if k != "_bits"} == {k:v for k,v in named.items() if k != "_bits"} and
              named["_bits"] == native.aligned_end_bit - native.start_bit and
              native.event == native_row(expected, previous, target), "Output differs from source projection")
        previous = expected["_gameloop"]
    check(native_encode(n.event for n in iter_game_events(wire)) == wire, "Independent writer differs")
    prefix_len = next((i for i, rec in enumerate(ledger) if i != rec[0]), len(ledger))
    prefix = named_encode(rows[:prefix_len], target)
    check(wire.startswith(prefix), "Consecutive prefix differs")
    ordinal_bytes = json.dumps(ledger, separators=(",", ":")).encode()
    receipt = dict(build=BUILD, root=ROOT, source_sha256=SOURCE, source_game_sha256=digest(raw),
                   target_protocol=schema["protocol_program"], wells_map_sha256=WELLS,
                   geometry=geometry, source_frames=source_info["frames"], current_references=refs,
                   counts=dict(Counter(r["_eventid"] for r in rows)), source_ordinals=len(rows),
                   omitted=source_info["frames"]-len(rows), contiguous_prefix=prefix_len,
                   changed_option_rows=sum(r["_eventid"] == 7 for r in rows),
                   wire_bytes=len(wire), wire_sha256=digest(wire), ledger_sha256=digest(ordinal_bytes),
                   prefix_sha256=digest(prefix), target_sync_verified=0, full_game_member=False)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "projection"
        stage.mkdir()
        (stage / "game-inputs.private.bin").write_bytes(wire)
        (stage / "ordinals.private.json").write_bytes(ordinal_bytes)
        (stage / "contiguous.private.bin").write_bytes(prefix)
        (stage / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        stage.rename(output)
    return receipt


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for argument in ("source", "gate", "wells", "controls", "old_exe", "target_exe", "output"):
        cli.add_argument(argument, type=Path)
    report = generate(**vars(cli.parse_args()))
    print(json.dumps({k:report[k] for k in ("source_ordinals", "contiguous_prefix", "counts", "wire_sha256")}))
