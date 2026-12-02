"""Verify physical Incendiary Elixir purchase frames in TEN and eight genuine 98785 replays."""

import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from build_extended_spikes_map import require
from encoders import encode_game_events
from initial_talent_tracker import compare, history, stat
from mpq_reader import MPQArchive
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from verify_public_replays_98785 import CASES, ROOT_KEY

TALENT = "GreymaneGilneanCocktailIncendiaryElixir"


def verify(path):
    fingerprint = sha256(path.read_bytes()).hexdigest()
    historical = fingerprint == SOURCE
    require(historical or (fingerprint in CASES and path.stat().st_size == CASES[fingerprint][0]), "Unexpected fixture")
    build = 41810 if historical else 98785
    protocol = load_protocol(41810 if historical else 96477)
    with closing(MPQArchive(path)) as arc:
        header = protocol.decode_replay_header(arc.header["user_data_header"]["content"])
        version = header["m_version"]
        require((version["m_build"], version["m_baseBuild"], header["m_dataBuildNum"]) == (build,)*3,
                "Unexpected replay build")
        if not historical:
            require(header["m_ngdpRootKey"]["m_data"].hex() == ROOT_KEY, "Different 98785 root")
        raw = arc.read_file("replay.tracker.events")
        game = arc.read_file("replay.game.events")
    tracker = list(protocol.decode_replay_tracker_events(raw))
    setup, heroes, levels = history(tracker)
    players = {player for player, (_, hero) in heroes.items() if hero == "HeroGreymane"}
    awards = []
    for row in tracker:
        if row.get("m_eventName") == b"TalentChosen" and any(n["m_key"] == b"PurchaseName" and
                n["m_value"] == TALENT.encode() for n in row["m_stringData"]):
            pid, = [n["m_value"] for n in row["m_intData"] if n["m_key"] == b"PlayerID"]
            require(pid in players, "Awarded to another hero")
            awards.append(stat(row["_gameloop"], pid, TALENT))
    ids = compare(awards, tracker, raw, protocol)
    wanted = {(row["_gameloop"]-1, row["m_intData"][0]["m_value"]): i for row,i in zip(awards,ids,strict=True)}
    matched = []
    if wanted:
        offset = prior = 0
        for i, row in enumerate(protocol.decode_replay_game_events(game)):
            tick = row["_gameloop"]
            size, tail = divmod(row["_bits"], 8)
            require(size > 0 and not tail, "Unaligned game input")
            uid = row["_userid"]["m_userId"]
            if row["_eventid"] == 110 and uid in setup and (tick, setup[uid][1]) in wanted:
                player = setup[uid][1]
                require(row["m_index"] == (9 if historical else 7), "Different physical selector")
                require(encode_game_events([{**row, "_gameloop":tick-prior}], protocol) == game[offset:offset+size],
                        "Selection bytes differ")
                level = max(lv for t,lv in levels[player] if t <= tick)
                require(level >= 7 and heroes[player][0] <= tick, "Selection before progression")
                matched.append(dict(player=player,user=uid,level=level,selector=row["m_index"],input_ordinal=i,
                                    input_loop=tick,award_ordinal=wanted.pop((tick,player)),award_loop=tick+1))
            offset += size
            prior = tick
        require(offset == len(game) and not wanted, "Missing input or unconsumed bytes")
    if historical:
        require([r["input_ordinal"] for r in matched] == [23337,25042], "Different TEN selections")
    return dict(sha256=fingerprint,build=build,greymane_players=len(players),observed_purchases=matched)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("replays", type=Path, nargs="+")
    args = cli.parse_args()
    rows = sorted((verify(f) for f in args.replays), key=lambda r:(r["build"],r["sha256"]))
    require(len(rows) == 9 and {r["sha256"] for r in rows} == set(CASES) | {SOURCE}, "Missing or duplicate fixture")
    print(json.dumps(dict(fixtures=rows), indent=2))
