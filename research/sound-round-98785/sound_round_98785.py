"""Compare the first physical sound reports and sync markers for seven 98785 recordings."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from first_sync_game import game, sound_key
from literal_inputs_98785 import CONTROLS, CURRENT, check, native_row, read_case
from opening_birth_wire import target_protocol
from opening_inputs_98785 import MORE
from opening_sound_roles import COMMON, STOCK, leave_one_out, role_order
from native_game_events import encode_game_events as native_encode
from mpq_reader import MPQArchive
from portable_sync_98348 import decode_sync, encode_sync
from predict_camp_captures import SOURCE
from sound_object_registry import minimum_allocations


def first_cycles(groups):
    cycles = {}
    for player, words in groups.items():
        if words[0] not in words[1:]:
            return None
        cycles[player] = words[:words.index(words[0], 1)]
    if set(cycles) != set(range(1,11)) or any(len(set(v)) != len(v) for v in cycles.values()):
        return None
    counts = sorted(len(v) for v in cycles.values())
    with_self, tested, valid = [], 0, 0
    for held in sorted(cycles):
        examples = {p: v for p, v in cycles.items() if p != held and len(v) == 11}
        if not examples:
            continue
        order = next(iter(examples.values()))
        if not all(v == order for v in examples.values()):
            continue
        if not all(v == order or v == order[:p] + order[p+1:] for p, v in cycles.items() if p != held):
            continue
        tested += 1
        if cycles[held] == order:
            with_self.append(held)
            valid += 1
        elif cycles[held] == order[:held] + order[held+1:]:
            valid += 1
    return dict(lengths=counts, held_out_with_an_independent_full_sequence=tested,
                held_out_matching_either_sequence=valid, full_sequence_players=with_self)


def inspect(path, fingerprint, size, source=False):
    build = 41810 if source else CURRENT
    if source:
        protocol, raw = game(path, fingerprint, build)
    else:
        protocol = target_protocol()
        raw, _, _, _ = read_case(path, fingerprint, size, build, protocol)
    with closing(MPQArchive(path)) as arc:
        tracker = arc.read_file("replay.tracker.events")
        mapped = protocol.decode_replay_details(arc.read_file("replay.details"))["m_cacheHandles"][-1][8:].hex()
        sync_wire = arc.read_file("replay.sync.events")
    setup = {}
    for event in protocol.decode_replay_tracker_events(tracker):
        if event["_gameloop"] > 0:
            break
        if event["_eventid"] == 9 and event["m_userId"] is not None:
            uid, player = event["m_userId"], event["m_playerId"]
            check(uid not in setup and player not in setup.values(), "Duplicate setup")
            setup[uid] = player
    check(set(setup.values()) == set(range(1,11)), "Ten players required")
    groups, descriptors = defaultdict(list), []
    first = None
    cursor = previous = 0
    words = set()
    checked = 0
    for ordinal, event in enumerate(protocol.decode_replay_game_events(raw)):
        tick, kind = event["_gameloop"], event["_eventid"]
        if tick > 1024:
            break
        uid = event["_userid"]["m_userId"]
        length, rem = divmod(event["_bits"], 8)
        check(length and not rem and cursor + length <= len(raw), "Bad game frame")
        if kind == 56 and tick <= 64:
            descriptors.append((tick, uid, sound_key(event)))
        if kind == 46:
            handle = event["m_sound"]
            if first is None:
                first = dict(ordinal=ordinal, loop=tick, player=setup[uid], word=handle)
            if tick <= first["loop"] + 100:
                groups[setup[uid]].append(handle)
            if not source:
                wire = native_encode([native_row(event, previous, protocol)])
                check(wire == raw[cursor:cursor + length], "Mismatched physical sound frame")
            words.add(handle)
            checked += 1
        cursor += length
        previous = tick
    first_ten = {p: v[:10] for p, v in groups.items()}
    complete = len(first_ten) == 10 and all(len(v) == 10 for v in first_ten.values())
    matched, roles = leave_one_out(first_ten, role_order(build)) if complete else (0, None)
    reverse = leave_one_out(first_ten, role_order(98348 if source else 41810))[0] if complete else 0
    row = dict(fixture=fingerprint, stock_dragon=mapped==STOCK, first=first, sound_events_through_1024=checked,
               fitted_held_out_players=matched, reversed_held_out_players=reverse,
               first_word_agrees_for_ten_players=complete and len({v[0] for v in groups.values()})==1)
    if matched == 10:
        row["common_word"] = roles[COMMON]
        row["consecutive_g1_roles_6_through_10"] = all(roles[i] >> 16 == 1 and
                roles[i] == roles[6] + (i-6) for i in range(6,11))
        if not source:
            row["minimum_allocations_if_98348_normal_allocator_applies"] = minimum_allocations(roles.values())
    if not source:
        row["first_cycle_until_common_word_repeats"] = first_cycles(groups)
        records = decode_sync(sync_wire)
        check(records and encode_sync(records)==sync_wire, "Sync round trip failed")
        row["sync_record_types"] = dict(sorted(Counter(r.event_id for r in records).items()))
        row["first_sync"] = [records[0].gameloop, records[0].event_id]
    return row, descriptors, words


def main(source, controls, extra):
    original, old_descriptors, _ = inspect(source, SOURCE, None, True)
    cases = [(controls/(h+".StormReplay"), h, n) for h,n in sorted(CONTROLS.items())]
    cases += [(extra/(h+".private.StormReplay"), h, n) for h,n in sorted(MORE.items())]
    rows = []
    for path, h, n in cases:
        row, descriptors, words = inspect(path, h, n)
        row["ordered_descriptors_users_loops_match_source"] = descriptors == old_descriptors
        row["descriptor_value_set_matches_source"] = {r[2] for r in descriptors} == {r[2] for r in old_descriptors}
        row["contains_ten_first_historical_word_through_1024"] = original["first"]["word"] in words
        rows.append(row)
    return dict(source=original, controls=rows, verified_target_ten_first_sound_word=None)


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("source","controls","extra"):
        cli.add_argument(key,type=Path)
    print(json.dumps(main(**vars(cli.parse_args())),indent=2))
