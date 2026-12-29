"""Audit pre-gameplay draws on the ordinary setup route, without supplying a gate-time state."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from struct import unpack

from active_order_98348 import advance, initialize
from active_reuse_98858 import EARLIER, PINS, cohort
from encoders import encode_initdata
from lift_protocol_98785 import Image, OLD_PE
from literal_inputs_98785 import SOURCE, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
import native_setup
from native_setup import SCHEMA_SHA256, compare_setup_with_official, decode_setup, reencode_setup_source
from opening_birth_wire import target_protocol
from project_resource_setup_98785 import render
from protocol_loader import load_protocol
from verify_active_order_98858 import TABLE, TABLE_ANCHOR, literal_init, literal_step, verify

PARTS = (8594, "4e63e4e1ababb24c5d36a052102f2f383f23ba932c7c0d9bbe979afd23a850b7")


def profile(setup):
    lobby = setup["m_lobbyState"]
    game = setup["m_gameDescription"]
    seed = lobby["m_randomSeed"]
    check(type(seed) is int and seed == game["m_randomValue"], "Different setup words")
    slots = lobby["m_slots"]
    check(len(slots) == 16 and game["m_maxPlayers"] == 10 and
          [row["m_observe"] for row in slots] == [0] * 10 + [1] * 6 and
          all(row.get("m_tandemLeaderUserId") is None for row in slots), "Unexpected roster")
    check([d["m_allowedRaces"] for d in game["m_slotDescriptions"]] == [(3, 4)] * 10 + [(3, 0)] * 6,
          "Different race masks")
    check(all(s["m_control"] == 2 for s in slots[:10]) and
          all(s["m_control"] in (0, 1, 2) and s["m_colorPref"]["m_color"] is not None
              and s["m_racePref"]["m_race"] is None for s in slots), "Unknown slot state")
    return seed, tuple((s["m_control"], s["m_racePref"]["m_race"]) for s in slots)


def read_current(raw):
    p = target_protocol()
    projected = p.decode_replay_initdata(raw)
    native = decode_setup(raw)
    checked = compare_setup_with_official(native, projected, p.typeinfos)
    check(reencode_setup_source(native) == raw, "Physical setup")
    return profile(projected["m_syncLobbyState"]), checked


def inspect(case):
    key, name, build, size = case
    path = Path(name)
    pinned(path, size, key)
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc, "replay.initData")
        header = target_protocol().decode_replay_header(arc.header["user_data_header"]["content"])
        check(header["m_version"]["m_build"] == build, "Build changed")
    if build == 41810:
        p = load_protocol(41810)
        value = p.decode_replay_initdata(raw)
        check(encode_initdata(value, p) == raw, "Physical original setup")
        result, count = profile(value["m_syncLobbyState"]), 0
    else:
        result, count = read_current(raw)
    return key, build, result, count


def normal_state(seed, entries, table_bytes):
    """Assumes the same owner, ordinary startup, retained setup and no other draws."""
    state = initialize(seed)
    check(state == literal_init(seed), "Input seed disagrees")
    table = unpack("<61I", table_bytes[:244])
    used = []
    for i, (control, option) in enumerate(entries):
        if control < 2 or option is not None:
            continue
        other = literal_step(state, table_bytes)
        state = advance(state, table)
        check(state == other, "Slot draw disagrees")
        used.append(i)
    final = advance(state, table)
    check(literal_step(state, table_bytes) == final, "Bank initializer draw disagrees")
    initial = initialize(final[0])
    check(literal_init(final[0]) == initial, "Bank initializer disagrees")
    return tuple(used), initial


def analyze(rows, observations, parts, table_bytes):
    old, current = cohort(observations)
    check([r[0] for r in rows] == sorted(old.keys() | current.keys()), "Reference order")
    check(len(table_bytes) == 248 and digest(table_bytes) == TABLE_ANCHOR, "Decision table")
    counts, totals, compared = {}, Counter(), Counter()
    for key, build, (seed, entries), nodes in rows:
        check(build == (98858 if key in current else old[key]["build"]), "Build")
        slots, _ = normal_state(seed, entries, table_bytes)
        check(slots[:10] == tuple(range(10)), "Missing player draws")
        counts.setdefault(build, Counter())[len(slots)] += 1
        totals[build] += len(slots) + 1
        compared[build] += nodes
    source, = [prof for key, _, prof, _ in rows if key == SOURCE]
    # Probe the unknown checksum field in memory. Neither word becomes a proposed setup.
    data = json.loads(pinned(parts, *PARTS))
    for word in (0, 0xffffffff):
        candidate, _ = read_current(render(data, word))
        check(candidate == source, "Projection changed a setup draw")
    used, _ = normal_state(*source, table_bytes)
    check(used == tuple(range(10)), "TEN draw list")
    return dict(earlier=EARLIER, current=PINS, parts=PARTS, source=SOURCE, schema=SCHEMA_SHA256,
                table=TABLE_ANCHOR, recordings=len(rows), agreeing_random_fields=len(rows),
                slot_draws=counts, conditional_draws_including_bank_initialization=totals,
                compared_nodes=compared, ten_slots=used, ten_bank_word_ordinal_one_based=len(used) + 1,
                projected_checksum_probes=2, intervening_activity_excluded=False,
                prior_state_assumed_unchanged=True, current_gate_state=None, first_target_slot=None)


def schema_check():
    path = Path(native_setup.__file__).with_name("native_setup_schema_98348.json")
    records = {r["id"]: r for r in json.loads(pinned(path, 46829, SCHEMA_SHA256))["records"]}
    check(records[775]["field_types"] == [776, 777, 778] and records[778]["element_type"] == 762 and
          records[762]["field_types"] == list(range(763, 774)), "Lobby placement")
    check([records[i]["element_type"] for i in (766, 760, 761, 767)] == [760, 761, 730, 3] and
          records[760]["bounds"]["max"] == 16 and records[3]["bounds"]["max"] == 0xffffffff,
          "Seed and slots")
    check(records[730]["field_types"] == list(range(731, 757)) and
          [records[j]["element_type"] for j in (731, 732, 733, 734, 735)] == [196, 757, 198, 128, 32] and
          records[128]["field_types"] == [129] and records[32]["field_types"] == [33] and
          [records[i]["kind"] for i in (732, 129, 33)] == ["OPTIONAL"] * 3 and
          [records[i]["element_type"] for i in (129, 33)] == [130, 34] and
          [records[i]["element_type"] for i in (130, 34)] == [126, 30] and
          [records[i]["bounds"]["max"] for i in (126, 30)] == [31, 254], "Slot option layout")


def audit(old, text, latest, index, observations, parts, jobs):
    schema_check()
    verify(old, text, latest)
    table = Image(pinned(old, *OLD_PE)).read(TABLE, 248)
    earlier, current = cohort(observations)
    paths = json.loads(index.read_bytes())
    check(paths.keys() == earlier.keys() | current.keys(), "Different recordings")
    cases = [(k, paths[k], 98858 if k in current else earlier[k]["build"],
              current[k] if k in current else Path(paths[k]).stat().st_size) for k in sorted(paths)]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(inspect, cases))
    return analyze(rows, observations, parts, table)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("old", "text", "latest", "index", "observations", "parts", "output"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--jobs", type=int, default=3)
    args = vars(cli.parse_args())
    output = args.pop("output")
    receipt = audit(**args)
    with output.open("xb") as stream:
        stream.write((json.dumps(receipt, sort_keys=True, indent=2) + "\n").encode())
    print(receipt["recordings"], receipt["slot_draws"], receipt["ten_bank_word_ordinal_one_based"])
