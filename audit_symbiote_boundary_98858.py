"""Check every Spike Burst input against physical TEN independently of boundary classification."""
import json
from argparse import ArgumentParser
from contextlib import closing
from pathlib import Path

from anchored_closes_98858 import read_parent
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events, iter_game_events
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol


def audit(source, baseline, candidate):
    pinned(source, 635140, SOURCE)
    with closing(MPQArchive(source)) as arc:
        raw = read_member(arc, "replay.game.events")
    old, new = load_protocol(41810), target_protocol()
    projected = read_parent(baseline, (243557, "2c1ee1c00d4ca39e9e19a3e326ae7183362ea6e224646b11e99ace6f78c899c4"),
        (400877, "5ac38c9e408436fc7238bad26b8748b05de212c64a80cc281f319e75749b97cb"), new)
    wire = (candidate/"game-inputs.private.bin").read_bytes()
    check(json.loads((candidate/"ordinals.private.json").read_bytes()) == [[6148, 1207, 27]]
          and len(projected) == 24278 and 6148 not in projected, "Ledger conflict")
    event, = new.decode_replay_game_events(wire)
    del event["_bits"]
    projected[6148] = event
    wanted = {i for i, row in projected.items() if row["_eventid"] == 27 and row["_userid"]["m_userId"] == 8
              and (row["m_abil"] or {}).get("m_abilLink") == 201}
    check(len(wanted) == 96, "Unexpected burst coverage")
    offset = 0
    for i, row in enumerate(old.decode_replay_game_events(raw)):
        width = row.pop("_bits") // 8
        offset += width
        if row["_eventid"] != 27 or row["_userid"]["m_userId"] != 8 or (row["m_abil"] or {}).get("m_abilLink") != 171:
            continue
        check(i in wanted and row["m_cmdFlags"] == 1048832, "Unaccounted historical burst")
        row["m_cmdFlags"] = 524544
        row["m_abil"]["m_abilLink"] = 201
        row["m_vector"] = None
        check(projected[i] == row, "Recorded payload changed")
        if i == 6148:
            check((offset-width, width, row["m_sequence"]) == (61286, 13, 120), "Physical witness")
            native = native_row(row, 0, new)
            check(encode_game_events([native]) == wire and [f.event for f in iter_game_events(wire)] == [native],
                  "Native payload differs")
        wanted.remove(i)
    check(not wanted and len(raw) == offset, "Input stream mismatch")
    print(json.dumps(dict(bursts=96, added=1, unchanged=95, wire_sha256=digest(wire))))


if __name__ == "__main__":
    parser = ArgumentParser()
    for arg in ("source", "baseline", "candidate"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    audit(args.source, args.baseline, args.candidate)
