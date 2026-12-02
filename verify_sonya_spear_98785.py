"""Reproduce the detached spear stream directly from TEN and independently check the native actor and card."""

import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path

from encoders import encode_game_events
from literal_inputs_98785 import ROOT_KEY, check, digest, native_row, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol


def audit(source, witness, parent, output):
    p = load_protocol(41810)
    target = target_protocol()
    pinned(source, 635140, SOURCE)
    pinned(witness, 1339241, "0ef4a186b74a127ad278612773af6abde0de018942d02d86f096bd69b9f321c1")
    expected, ordinals = [], []
    profiles = []
    for path, protocol, build, issue, heroic, flags in (
        (source, p, 41810, 148, None, 0x200100),
        (witness, target, 98785, 258, 255, 0x100100),
    ):
        with closing(MPQArchive(path)) as arc:
            h = protocol.decode_replay_header(arc.header["user_data_header"]["content"])
            check(
                h["m_version"]["m_build"] == h["m_version"]["m_baseBuild"] == h["m_dataBuildNum"] == build
                and (build == 41810 or h["m_ngdpRootKey"]["m_data"].hex() == ROOT_KEY),
                "Wrong header",
            )
            tracker = list(protocol.decode_replay_tracker_events(read_member(arc, "replay.tracker.events")))
            game = read_member(arc, "replay.game.events")
        (hero,) = (
            r for r in tracker if r.get("m_unitTypeName") == b"HeroBarbarian" and r["_gameloop"] < 100
        )
        player = hero["m_controlPlayerId"]
        (user,) = (r["m_userId"] for r in tracker if r["_eventid"] == 9 and r["m_playerId"] == player)
        heroic_name = (
            b"BarbarianHeroicAbilityWrathoftheBerserker"
            if build == 41810
            else b"BarbarianHeroicAbilityLeap"
        )
        (gate,) = (
            r["_gameloop"]
            for r in tracker
            if r.get("m_eventName") == b"TalentChosen"
            and any(
                x["m_key"] == b"PurchaseName" and x["m_value"] == heroic_name for x in r["m_stringData"]
            )
            and any(x["m_key"] == b"PlayerID" and x["m_value"] == player for x in r["m_intData"])
        )
        offset = previous = 0
        counts = Counter()
        for i, r in enumerate(protocol.decode_replay_game_events(game)):
            tick = r["_gameloop"]
            n, rest = divmod(r["_bits"], 8)
            check(n and not rest, "Invalid boundary")
            if r["_eventid"] == 27 and r["m_abil"] is not None and r["_userid"]["m_userId"] == user:
                code = r["m_abil"]["m_abilLink"]
                (shape,) = r["m_data"]
                if shape in ("TargetPoint", "TargetUnit"):
                    check(
                        (shape == "TargetUnit" and code == 261)
                        or (shape == "TargetPoint" and (code == issue or (code == heroic and tick > gate))),
                        "Another targeted command on the primary player",
                    )
                    counts[(shape, code)] += 1
                if code == issue:
                    check(
                        shape == "TargetPoint"
                        and r["m_cmdFlags"] == flags
                        and set(r["m_data"]["TargetPoint"]) == {"x", "y", "z"}
                        and all(r.get(k) is None for k in ("m_unitGroup", "m_vector", "m_otherUnit"))
                        and r["m_abil"]["m_abilCmdData"] is None
                        and r["m_abil"]["m_abilCmdIndex"] == 0,
                        "Source modifiers differ",
                    )
                    frame = game[offset : offset + n]
                    check(
                        encode_game_events([dict(r, _gameloop=tick - previous)], protocol) == frame,
                        "Physical frame differs",
                    )
                    if build == 98785:
                        check(
                            native_encode([native_row(r, previous, target)]) == frame, "Native wire differs"
                        )
                    else:
                        row = {k: v for k, v in r.items() if k != "_bits"}
                        row.update(
                            m_cmdFlags=1048832,
                            m_vector=None,
                            m_abil={"m_abilLink": 258, "m_abilCmdIndex": 0, "m_abilCmdData": None},
                        )
                        expected.append(row)
                        ordinals.append([i, tick, 27])
            previous = tick
            offset += n
        check(offset == len(game) and counts["TargetUnit", 261] == 182, "Incomplete stream or rival card")
        profiles.append(
            dict(
                build=build,
                heroic_award_loop=gate,
                spear=counts["TargetPoint", issue],
                alternate_point=counts["TargetPoint", heroic],
                unit_targets=counts["TargetUnit", 261],
            )
        )
    check(
        [r["spear"] for r in profiles] == [58, 32] and [r["alternate_point"] for r in profiles] == [0, 7],
        "Different source or native coverage",
    )
    reserved = {
        r[0]
        for r in json.loads(
            pinned(parent, 349123, "26a4a05f20258e071ed58ac25ba4378011584744dd702d041bea18aa65ed9f2c")
        )
    }
    wire = (output / "game-inputs.private.bin").read_bytes()
    ledger = (output / "ordinals.private.json").read_bytes()
    native = [
        native_row(r, expected[i - 1]["_gameloop"] if i else 0, target) for i, r in enumerate(expected)
    ]
    check(
        len(reserved) == 21237
        and not (reserved & {r[0] for r in ordinals})
        and json.dumps(ordinals, separators=(",", ":")).encode() == ledger
        and encode_game_events(expected, target) == native_encode(native) == wire
        and [v.event for v in iter_game_events(wire)] == native
        and [{k: v for k, v in r.items() if k != "_bits"} for r in target.decode_replay_game_events(wire)]
        == expected,
        "Wrong ordinals, previous overlap or reconstructed stream",
    )
    return dict(
        physical_cards=profiles,
        checked_original_rows=len(expected),
        parent_overlap=0,
        game_bytes=len(wire),
        game_sha256=digest(wire),
        ledger_bytes=len(ledger),
        ledger_sha256=digest(ledger),
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "witness", "parent", "output"):
        cli.add_argument(name, type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())), indent=2))
