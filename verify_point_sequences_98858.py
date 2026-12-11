"""Independently recover the bounded update sequences for TEN and compare against the merged bytes."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from first_sync_game import game
from literal_inputs_98785 import SOURCE, check, native_row, named_encode, native_encode, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip

WIRE = (167150, "9999d38bc814c30cae907b2782eda0747e083f9300ecc75e46040c14acc5ec31")
LEDGER = (311544, "67a9874dfbe6a410020f7ee74b8e22a8175450a43c95c24dc84b823672bfe8ab")
R8 = (4214430, "50328fad2a8e7808b978ace43e30a49ba175515998c83887a93305ca63e5af8d")


def bounded_updates(commands):
    projected = {}
    starts = [i for i, (_,r) in enumerate(commands) if r["_eventid"] in (25,27,101,102)]
    for left, right in zip(starts, starts[1:]):
        first, after = commands[left][1], commands[right][1]
        if first["_eventid"] != 27 or after["_eventid"] != 27 or first["m_sequence"] is None:
            continue
        sequence = first["m_sequence"]
        if not (after["m_sequence"] == sequence+1 and first["m_cmdFlags"] == 0x100108 and
                first["m_abil"] is None and set(first["m_data"]) == {"TargetPoint"} and
                first["m_otherUnit"] is None and first["m_unitGroup"] is None):
            continue
        updates = commands[left+1:right]
        if updates and updates[-1][1]["_eventid"] == 103 and updates[-1][1]["m_state"] == 0:
            updates = updates[:-1]
        if not updates or any(r["_eventid"] != 104 for _, r in updates):
            continue
        ticks = [r["_gameloop"] for _,r in updates]
        if len(set(ticks)) != len(ticks) or ticks[0] != first["_gameloop"]:
            continue
        if updates[0][1]["m_target"] == first["m_data"]["TargetPoint"]:
            continue
        for index, (ordinal, r) in enumerate(updates):
            if r["m_sequence"] is None:
                projected[ordinal] = ({**strip(r), "m_sequence": sequence}, index == 0)
    return projected


def verify(source, reference, output):
    old, source_wire = game(source, SOURCE, 41810)
    per_user = defaultdict(list)
    for i, r in enumerate(old.decode_replay_game_events(source_wire)):
        if r["_eventid"] in (25,27,101,102,103,104,105):
            per_user[r["_userid"]["m_userId"]].append((i,r))
    expected = {}
    for commands in per_user.values():
        expected.update(bounded_updates(commands))
    target = target_protocol()
    wire = pinned(output/"game-inputs.private.bin", *WIRE)
    ledger = json.loads(pinned(output/"ordinals.private.json", *LEDGER))
    seen = set()
    counts = Counter()
    previous = offset = 0
    for (ordinal, tick, kind), row in zip(ledger, target.decode_replay_game_events(wire), strict=True):
        size, remainder = divmod(row["_bits"], 8)
        check(not remainder and row["_gameloop"] == tick and row["_eventid"] == kind, "Bad output ledger")
        if ordinal in expected:
            exp, first = expected[ordinal]
            check(strip(row) == exp, "Current row differs from independently recovered sequence")
            named = named_encode([{**row, "_gameloop": tick-previous}], target)
            check(wire[offset:offset+size] == named == native_encode([native_row(row, previous, target)]),
                  "Current physical frame differs")
            seen.add(ordinal)
            counts["first" if first else "later"] += 1
        offset, previous = offset+size, tick
    check(seen == set(expected) and offset == len(wire), "Incomplete coverage")
    pinned(reference, *R8)
    with closing(MPQArchive(reference)) as archive:
        prior = read_member(archive, "replay.game.events")
    check_prior = Counter()
    for i, row in enumerate(target.decode_replay_game_events(prior)):
        if i in expected:
            fields = strip(row)
            check({**fields, "m_sequence": expected[i][0]["m_sequence"]} == expected[i][0],
                  "Historical intermediate disagrees outside sequence")
            label = "same" if fields == expected[i][0] else "absent" if fields["m_sequence"] is None else "different"
            check_prior[label] += 1
    check(sum(check_prior.values()) == len(expected), "Incomplete earlier intermediate")
    return dict(build=98858, recovered_updates=dict(counts), old_intermediate_sequence=dict(check_prior),
                projected_stream_sha256=WIRE[1], verified_physical_rows=len(seen), verified_target_sync_records=0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for item in ("source", "reference", "output"):
        cli.add_argument(item, type=Path)
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2))
