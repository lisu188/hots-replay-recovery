"""Bound first-footman tag bits from projected occupancy, later references and physical controls."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from encoders import encode_tracker_events
from first_sound_timing import verify_manifest
from first_wave_98785 import analyze_recording
from literal_inputs_98785 import CURRENT, DRAGON, check, digest, pinned
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_unit_tags import components, references
from unit_generation_evidence import BLOCKER_TYPES
from unit_slot_pool import GENERATION_MASK, SLOT_LIMIT, UnitSlotPool
from verify_signed_tracker import frames
from wave_birth_shapes_98785 import info, shape, vint

TRACK = "d61bdc39dcd255614372eec841a8ad19ac6b4924e3bab8be5e5b35ba30268fc5"
GAME = "c6de2d85c7628295ca5ccabc33cdd073310443c176ff6c224baad428590a0d3c"
BLAST = "7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79"
OLD_COHORT = "e78b8a3bbca961d15db529fb487c154fe24736d7822e1ae1e1ff65f5b6babc57"
DRAGON4 = {
    DRAGON: 1454835,
    "43fcbbf825cfa696a3247895f0076dd86dfd0d0c5d0bdccea9966b043a0a4093": 1235078,
    "52ce5ee255383b6d7c36919d2bc0cded5a6b0a785b8149aa4bcee7c3b03ee734": 1081143,
    "9c4428f2fee3e1195a40001a52c77efde024220353e977b14c9064d5cff5c1aa": 1351155,
}


def tag(row):
    return row["m_unitTagIndex"], row["m_unitTagRecycle"]


def controls(case):
    path, h, b, size = case
    pinned(path, size, h)
    wave, blockers, pre, old = analyze_recording(path, h, b)
    ordinal, _, _, first = wave[0]
    p = load_protocol(41810) if b == 41810 else target_protocol()
    with closing(MPQArchive(path)) as arc:
        raw = arc.read_file("replay.tracker.events")
    all_rows = frames(raw, p)
    first_row, previous, offset, length = all_rows[ordinal]
    check(
        tag(first_row) == first and first_row["m_unitTypeName"] == b"FootmanMinion", "Unexpected first wave"
    )
    same_slot = [
        (i, r, prev, off, n)
        for i, (r, prev, off, n) in enumerate(all_rows)
        if r["_eventid"] in (1, 2, 6) and r["m_unitTagIndex"] == first[0]
    ]
    previous_birth = next(
        (x for x in reversed(same_slot) if x[0] < ordinal and x[1]["_eventid"] in (1, 6)), None
    )
    first_death = next(
        (x for x in same_slot if x[0] > ordinal and x[1]["_eventid"] == 2 and tag(x[1]) == first), None
    )
    later_birth = next((x for x in same_slot if x[0] > ordinal and x[1]["_eventid"] in (1, 6)), None)
    for item in (previous_birth, (ordinal, first_row, previous, offset, length), first_death, later_birth):
        if item:
            i, r, prev, off, n = item
            check(
                encode_tracker_events([{**r, "_gameloop": r["_gameloop"] - prev}], p) == raw[off : off + n],
                "Physical life frame differs",
            )
    if later_birth:
        check(tag(later_birth[1])[1] > first[1], "Nonmonotone subsequent generation")
    return dict(
        build=b,
        sha256=h,
        first_loop=first_row["_gameloop"],
        first_tag=first,
        first_six=old["first_six_tags"],
        previous_visible_high_water=old["previous_visible_high_water"],
        first_is_next_clean=first == (max(i for i, g in pre) + 1, 1),
        first_wave_gen2_blockers=old["generation_two_blocker_reuses"],
        prior_same_slot_type=previous_birth[1]["m_unitTypeName"].decode() if previous_birth else None,
        first_death_loop=first_death[1]["_gameloop"] if first_death else None,
        next_visible_birth_loop=later_birth[1]["_gameloop"] if later_birth else None,
        next_visible_tag=tag(later_birth[1]) if later_birth else None,
        intermediate_unobserved_generations=tag(later_birth[1])[1] - first[1] - 1 if later_birth else None,
    )


def template(source):
    p = load_protocol(41810)
    with closing(MPQArchive(source)) as arc:
        raw = arc.read_file("replay.tracker.events")
    r, prev, off, n = frames(raw, p)[328]
    frame = shape(r["_gameloop"] - prev, *info(r))
    check(
        r["_gameloop"] == 691
        and r["m_unitTypeName"] == b"FootmanMinion"
        and tag(r) == (102, 2)
        and frame.fill(*tag(r)) == raw[off : off + n],
        "Unknown first footman or physical source shape",
    )
    return frame


def fixed_bits(values):
    check(values and len({len(v) for v in values}) == 1, "Masks require aligned alternatives")
    masks = bytearray()
    fixed = bytearray()
    for column in zip(*values):
        same = 255
        for value in column:
            same &= ~(column[0] ^ value)
        masks.append(same)
        fixed.append(column[0] & same)
    return bytes(fixed), bytes(masks)


def witness(blockers, chosen, first_free, generation):
    pool = UnitSlotPool()
    opened = [pool.allocate() for _ in range(first_free)]
    if chosen >= first_free:
        while len(opened) <= chosen:
            opened.append(pool.allocate())
        result = opened[chosen]
    else:
        check(chosen in blockers, "Nonblocker initial slot cannot be reused under the selected hypothesis")
        for i in sorted(blockers - {chosen}, reverse=True):
            pool.retire(opened[i])
        pool.drain()
        pool.retire(opened[chosen])
        pool.drain()
        result = pool.allocate()
    while result[1] < generation:
        pool.retire(result)
        pool.drain()
        result = pool.allocate()
    check(result == (chosen, generation), "Alternative allocation history differs")
    return result


def measure(track, game, frame):
    p = target_protocol()
    check(track[-len(frame.prefix) :] == frame.prefix, "Physical fragment does not end at the slot")
    pre = [r for r, *_ in frames(track[: -len(frame.prefix)], p)]
    births = {tag(r): r for r in pre if r["_eventid"] in (1, 6)}
    deaths = {tag(r) for r in pre if r["_eventid"] == 2}
    blockers = {i for (i, g), r in births.items() if r["m_unitTypeName"] in BLOCKER_TYPES}
    first_free = len(births)
    check(
        first_free == 182
        and deaths == {(i, 1) for i in blockers}
        and len(blockers) == 54
        and set(births) == {(i, 1) for i in range(first_free)},
        "Different conditional pool occupancy",
    )
    records = list(p.decode_replay_game_events(game))
    hits = Counter()
    slots = Counter()
    generations = Counter()
    for j, path, parent, key, word in references(records):
        if word and records[j]["_gameloop"] >= 691:
            slot, g = components(word, 22)
            slots[slot] += 1
            generations[g] += 1
            hits[records[j]["_eventid"]] += 1
    for r in records:
        if r["_eventid"] == 36 and r["_gameloop"] >= 691 and r["m_unit"]:
            slot, g = components(r["m_unit"], 22)
            slots[slot] += 1
            generations[g] += 1
            hits[36] += 1
    check(
        set(generations) == {1}
        and set(slots).isdisjoint(blockers)
        and all((i, 1) in births for i in slots),
        "Later reconstructed tag outside initial survivors",
    )
    ordinary = set(range(SLOT_LIMIT))
    surviving = set(range(first_free)) - blockers
    late_only = ordinary - set(slots)
    retained = ordinary - surviving
    narrow = sorted([(i, 2) for i in blockers] + [(first_free, 1)])
    for pair in narrow:
        witness(blockers, pair[0], first_free, pair[1])
    fixed, mask = fixed_bits([frame.fill(*pair) for pair in narrow])
    # Lower gen1 is precluded on a recycled blocker. Other slots can be
    # reached by hidden allocations above high water without touching retained slots.
    for trial in ((min(blockers), 3), (max(blockers), 64), (first_free + 1, 1), (SLOT_LIMIT - 1, 2)):
        witness(blockers, trial[0], first_free, trial[1])
    slotv, slotm = fixed_bits([vint(i) for i in sorted(retained)])
    # The first generation byte can be any even value: values 1..128
    # cover both continuation states except zero as a complete one-byte generation.
    genv, genm = fixed_bits([vint(g)[:1] for g in range(1, 129)])
    broad_v = frame.prefix + slotv + frame.between + genv
    broad_m = b"\xff" * len(frame.prefix) + slotm + b"\xff" * len(frame.between) + genm
    any_v, any_m = fixed_bits([vint(i)[:1] for i in sorted(ordinary)])
    late_v, late_m = fixed_bits([vint(i)[:1] for i in sorted(late_only)])
    # All ordinary possible slot integers are nonnegative, so the first signed
    # VInt's sign bit is clear independently of choosing a retirement schedule.
    prefix_v = frame.prefix + any_v
    prefix_m = b"\xff" * len(frame.prefix) + any_m
    data = {
        "nonnegative-prefix.value.private.bin": prefix_v,
        "nonnegative-prefix.mask.private.bin": prefix_m,
        "small-model.value.private.bin": fixed,
        "small-model.mask.private.bin": mask,
        "retained-prefix.value.private.bin": broad_v,
        "retained-prefix.mask.private.bin": broad_m,
    }
    return data, dict(
        complete_conditional_prefix_records=len(pre),
        partial_bytes=len(track),
        partial_sha256=digest(track),
        slot_first_byte_offset_zero_based=len(track),
        observed_future_game_references=sum(slots.values()),
        future_reference_event_types=dict(sorted(hits.items())),
        future_reference_generations=dict(generations),
        distinct_future_initial_slots=len(slots),
        future_only_exclusions=sorted(slots),
        future_only_slot_superset=len(late_only),
        future_only_first_slot_byte=[late_v.hex(), late_m.hex()],
        ordinary_first_slot_byte=[any_v.hex(), any_m.hex()],
        ordinary_pool_slots=SLOT_LIMIT,
        retained_initial_occupants=len(surviving),
        retained_slots_possible=len(retained),
        minimum_retained_possible_slot=min(retained),
        fixed_slot_bytes={"value": slotv.hex(), "mask": slotm.hex()},
        first_generation_byte={"value": genv.hex(), "mask": genm.hex()},
        fixed_field_marker_bytes=frame.between.hex(),
        marker_offset_zero_based=len(track) + 2,
        right_aligned_suffix_bytes=len(frame.suffix),
        conditional_wave_record_lengths=sorted({len(frame.fill(182, g)) for g in (1, 64, 8192, (1 << 20))}),
        no_hidden_candidates=len(narrow),
        no_hidden_unique_frame_lengths=sorted({len(frame.fill(*v)) for v in narrow}),
        no_hidden_known_bits=sum(n.bit_count() for n in mask),
        no_hidden_frame_bits=8 * len(mask),
        no_hidden_slot_generation_examples=[list(pair) for pair in narrow],
        prefix_bytes_before_slot=len(frame.prefix),
        actual_target_slot=None,
        actual_target_generation=None,
        additional_contiguous_complete_bytes=0,
        first_unknown_byte_allocation_independent_known_bits=any_m[0].bit_count(),
    )


def generate(source, track, game, blast, old_manifest, old_summary, current, extra, out, jobs):
    check(not out.exists(), "Choose a fresh mask output directory")
    pinned(source, 635140, SOURCE)
    pinned(blast, 2226033, BLAST)
    known = pinned(track, 19229, TRACK)
    wire = pinned(game, 187576, GAME)
    cohort = json.loads(pinned(old_summary, 31365, OLD_COHORT))
    lookup = {h: Path(path) for path, h, b in verify_manifest(json.loads(old_manifest.read_bytes()))}
    cases = [
        (lookup[r["sha256"]], r["sha256"], r["build"], r["replay_bytes"])
        for r in cohort["controls"]
        if r["build"] != 98785
    ]
    for h, size in DRAGON4.items():
        cases.append(((current if h == DRAGON else extra) / (h + ".private.StormReplay"), h, CURRENT, size))
    with ProcessPoolExecutor(jobs) as pool:
        samples = list(pool.map(controls, cases))
    data, domain = measure(known, wire, template(source))
    with TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "stage"
        stage.mkdir()
        for name, raw in data.items():
            (stage / name).write_bytes(raw)
        stage.rename(out)
    return dict(
        build=98785,
        target_map_sha256=BLAST,
        game_sha256=GAME,
        domain=domain,
        controls=samples,
        masks={n: dict(bytes=len(raw), sha256=digest(raw)) for n, raw in data.items()},
        verified_target_sync_records=0,
        actual_target_simulation_verified=False,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in (
        "source",
        "track",
        "game",
        "blast",
        "old_manifest",
        "old_summary",
        "current",
        "extra",
        "out",
    ):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--jobs", type=int, choices=(1, 2, 3), default=2)
    print(json.dumps(generate(**vars(cli.parse_args())), indent=2))
