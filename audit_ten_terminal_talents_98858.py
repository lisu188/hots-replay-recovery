"""Independently remove new talent summaries from a sparse terminal tracker batch."""
from argparse import ArgumentParser
import json
from pathlib import Path

from audit_terminal_talents_98858 import compare, source_values
from encoders import encode_tracker_events
from literal_inputs_98785 import SOURCE, check, digest, pinned
from match_end_score_98858 import DEAD, TALENTS
from match_objectives_98858 import number
from offline_checkpoint_98858 import record
from opening_birth_wire import target_protocol
from talent_inverse_98858 import read_report
from ten_terminal_talents_98858 import PROOF
from terminal_player_stats_98858 import LOCUST_TALENTS_REPORT
from terminal_talents_98858 import json_bytes
from verify_signed_tracker import frames

PRIOR = "ccb25583cc44cf1c2850bc0fc52d8c8338558f4b0703db2b925cbf4a4b51f1a9"
CURRENT = "9e0ed53259e076466b68a0aadba8747e27d8b9bca77c7f7078c3816dd1166613"
WIRE = "terminal.private.bin"
INDEX = "wire-index.private.json"
SCORE = "time-spent-dead-score.private.json"
PART = "partial-talents.private.json"


def separate(wire, index, clock, previous, present, protocol):
    check(set(previous) < set(present) <= set(range(1, 11)), "Invalid player sets")
    schedule = [(i, name) for i in range(1, 11) for name in ((DEAD, TALENTS) if i in present else (DEAD,))]
    kept, earlier, summaries = bytearray(), [], []
    cursor = 0
    for (row, _, offset, size), item, (player, name) in zip(frames(wire, protocol), index, schedule, strict=True):
        check(offset == cursor and row["_gameloop"] == clock and row["m_eventName"] == name and
              number(row, "m_intData", b"PlayerID") == player, "Wrong terminal frame or ordering")
        check(item == dict(player=player, event=name.decode(), offset=offset, length=size), "Changed frame index")
        cursor += size
        if name == TALENTS:
            summaries.append(row)
            if player not in previous:
                continue
        earlier.append(dict(item, offset=len(kept)))
        # Every omitted frame occurs after the first death frame and has delta zero.
        kept.extend(wire[offset:cursor])
    check(cursor == len(wire), "Unindexed terminal bytes")
    return bytes(kept), json_bytes(earlier), encode_tracker_events(summaries, protocol)


def audit(original, observations, batch):
    prior = read_report(observations/"terminal-player-stats-41-98858.json", PRIOR)
    report = read_report(batch/"receipt.json", CURRENT)
    source = observations/"audit-ten-locust-talents-98858.json"
    read_report(source, PROOF)
    talent = read_report(observations/"terminal-talents-51-98858.json", LOCUST_TALENTS_REPORT)
    check(report["original"] == prior["original"] == SOURCE and
          report["dependencies"]["deaths"] == prior["dependencies"]["deaths"] and
          report["dependencies"]["talents"] == LOCUST_TALENTS_REPORT, "Incorrect dependencies")
    data = {n: pinned(batch/n, r["bytes"], r["sha256"]) for n, r in report["files"].items()}
    wire, ix = data[WIRE], json.loads(data[INDEX])
    clock = prior["conditional_clock"]
    players = prior["complete_talent_digests"], report["complete_talent_digests"]
    codec = target_protocol()
    old_wire, old_index, talents = separate(wire, ix, clock, *players, codec)
    check(all(record(raw) == prior["files"][name] for name, raw in
              ((WIRE, old_wire), (INDEX, old_index), (SCORE, data[SCORE]))), "Older tracker or score changed")
    check(digest(talents) == talent["wire_sha256"] and digest(data[PART]) == talent["partial_sha256"] and
          talent["inverse"]["prior_partial_sha256"] == prior["files"][PART]["sha256"], "Wrong talent data")
    values = source_values(original, source)
    complete = compare(values, clock, talents, json.loads(data[PART]))
    check(complete == len(players[1]), "Incomplete terminal summaries")
    changed = [dict(item) for item in ix]
    changed[1]["length"] += 1
    for raw, index, tick in [(wire, changed, clock), (wire, ix[:-1], clock), (wire, ix, clock+1),
                             (wire, ix[::-1], clock)]:
        try:
            separate(raw, index, tick, *players, codec)
        except ValueError:
            continue
        raise ValueError("Unexpectedly accepted a modified terminal record")
    return dict(source=SOURCE, build=98858, prior=PRIOR, current=CURRENT, clock=clock,
                records=len(ix), prior_records=len(json.loads(old_index)), restored=record(old_wire),
                restored_index=record(old_index), unchanged_scores=record(data[SCORE]),
                added_players=sorted(set(players[1])-set(players[0])), negative_checks=4,
                native_playback_verified=False, target_sync_values=0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("original", "observations", "batch"):
        cli.add_argument(name, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2, sort_keys=True))
