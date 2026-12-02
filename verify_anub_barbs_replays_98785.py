"""Pair one recorded Bed of Barbs selection and award in each pinned replay."""

import argparse
from contextlib import closing
import json
from pathlib import Path

from build_extended_spikes_map import pinned, require
from encoders import encode_game_events
from initial_talent_tracker import compare, history, stat
from mpq_reader import MPQArchive
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from literal_inputs_98785 import ROOT_KEY


CONTROL = "6d807d51907a6b629a5d0d95048aaaf7ae591d206bb64556dbaf7fdc71819288"
TALENT = "AnubarakMasteryBedOfBarbs"


def verify(path, fingerprint, size, build, schema, selector, level):
    require(len(pinned(path, fingerprint)) == size, "Different replay length")
    protocol = load_protocol(schema)
    with closing(MPQArchive(path)) as arc:
        header = protocol.decode_replay_header(arc.header["user_data_header"]["content"])
        version = header["m_version"]
        require((version["m_build"], version["m_baseBuild"], header["m_dataBuildNum"]) == (build,)*3,
                "Different replay build")
        if build == 98785:
            require(header["m_ngdpRootKey"]["m_data"].hex() == ROOT_KEY, "Different current root")
        raw = arc.read_file("replay.tracker.events")
        game = arc.read_file("replay.game.events")
    tracker = list(protocol.decode_replay_tracker_events(raw))
    setup, heroes, levels = history(tracker)
    award, = [r for r in tracker if r.get("m_eventName") == b"TalentChosen" and any(
        pair["m_key"] == b"PurchaseName" and pair["m_value"] == TALENT.encode() for pair in r["m_stringData"])]
    pid, = [n["m_value"] for n in award["m_intData"] if n["m_key"] == b"PlayerID"]
    award_tick = award["_gameloop"]
    require(heroes[pid][1] == "HeroAnubarak" and heroes[pid][0] < award_tick, "Different talent owner")
    require(max(lv for tick, lv in levels[pid] if tick < award_tick-1) == level, "Different prior level")
    tracker_ord, = compare([stat(award_tick,pid,TALENT)], tracker, raw, protocol)
    offset = prior = 0
    inputs = []
    for ordinal, row in enumerate(protocol.decode_replay_game_events(game)):
        size_bytes, tail = divmod(row["_bits"], 8)
        require(not tail and size_bytes > 0, "Invalid game frame")
        tick, uid = row["_gameloop"], row["_userid"]["m_userId"]
        if row["_eventid"] == 110 and tick == award_tick-1 and uid in setup and setup[uid][1] == pid:
            require(row["m_index"] == selector and
                    encode_game_events([{**row, "_gameloop":tick-prior}],protocol) == game[offset:offset+size_bytes],
                    "Different source input")
            inputs.append(ordinal)
        offset += size_bytes
        prior = tick
    input_ord, = inputs
    require(offset == len(game), "Trailing game data")
    return dict(replay_sha256=fingerprint, build=build, recorded_prior_level=level, selector=selector,
                selection_ordinal=input_ord, selection_loop=award_tick-1, award_ordinal=tracker_ord, award_loop=award_tick)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("control", type=Path)
    args = cli.parse_args()
    source = verify(args.source, SOURCE, 635140, 41810, 41810, 10, 7)
    control = verify(args.control, CONTROL, 1148070, 98785, 96477, 3, 4)
    print(json.dumps(dict(source=source,stock_control=control,custom_map_replay_verified=False), indent=2))
