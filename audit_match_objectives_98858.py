"""Reproduce the detached TEN statistics from the physical source frames and an independent score join."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
import json
from pathlib import Path

from encoders import encode_tracker_events
from literal_inputs_98785 import SOURCE, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol


def audit(original, output, score):
    check(digest(original.read_bytes()) == SOURCE, "Original differs")
    old = load_protocol(41810)
    with closing(MPQArchive(original)) as arc:
        raw = read_member(arc,"replay.tracker.events")
        slots = old.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
    source = list(old.decode_replay_tracker_events(raw))
    gate, = (r["_gameloop"] for r in source if r.get("m_eventName") == b"GatesOpen")
    birth = {(r["m_unitTagIndex"],r["m_unitTagRecycle"]):r["m_unitTypeName"] for r in source if r["_eventid"] == 1}
    death = {}
    for r in source:
        if r["_eventid"] == 2:
            typ = birth.get((r["m_unitTagIndex"],r["m_unitTagRecycle"]))
            if typ in {b"TownTownHallL2",b"TownTownHallL3"}:
                check(r["_gameloop"] not in death, "Two hall deaths on one tick")
                death[r["_gameloop"]] = typ.decode()
    targets,ordinals,partials = [],[],[]
    towns = {}
    losses,globes = Counter(),Counter()
    for i,r in enumerate(source):
        ev = r.get("m_eventName")
        t = r["_gameloop"]
        if ev == b"TownStructureInit":
            fields = {v["m_key"]:v["m_value"] for v in r["m_intData"]}
            towns[fields[b"TownID"]] = fields[b"Team"]
        if ev == b"RegenGlobePickedUp":
            globes[r["m_intData"][0]["m_value"]] += 1
        if ev == b"TownStructureDeath":
            town = r["m_intData"][0]["m_value"]
            losses[towns[town]] += 1
            partials.append(dict(ordinal=i,loop=t,town_id=town,unit_type=death[t],game_time=(t-gate)*256,
                                 source_participants=[v["m_value"] for v in r["m_intData"][1:]],
                                 target_participants=None))
        if ev == b"LevelUp":
            if r["m_intData"][1]["m_value"] == 1:
                continue
        elif ev not in (b"JungleCampCapture",b"DragonKnightActivated"):
            continue
        row = {k:v for k,v in r.items() if k != "_bits"}
        if ev != b"LevelUp":
            delay = int(ev == b"JungleCampCapture")
            check([v["m_key"] for v in r["m_fixedData"]] == [b"TeamID"],"Unexpected historical fixed keys")
            row["m_fixedData"] = r["m_fixedData"] + [{"m_key":b"GameTime","m_value":(t-gate-delay)*256}]
        targets.append(row)
        ordinals.append(i)
    actual = (output/"objectives.private.bin").read_bytes()
    decoded = [{k:v for k,v in r.items() if k != "_bits"} for r in target_protocol().decode_replay_tracker_events(actual)]
    check(targets == decoded and encode_tracker_events(targets,target_protocol()) == actual, "Conditional tracker stream")
    check(json.loads((output/"ordinals.private.json").read_bytes()) == ordinals, "Source ordinals")
    check(json.loads((output/"town-fields.private.json").read_bytes()) == partials, "Partial town fields")
    board, = (r for r in source if r["_eventid"] == 11)
    level, = (r["m_values"] for r in board["m_instanceList"] if r["m_name"] == b"Level")
    expected = {name:{} for name in ("TeamLevel","LessThan3TownStructuresLost","RegenGlobes")}
    for r in source:
        if r["_eventid"] != 9:
            continue
        slot = slots[r["m_slotId"]]
        idx = slot["m_workingSetSlotId"]
        expected["TeamLevel"][str(idx)] = level[idx][0]["m_value"]
        expected["RegenGlobes"][str(idx)] = globes[r["m_playerId"]]
        expected["LessThan3TownStructuresLost"][str(idx)] = int(losses[slot["m_teamId"]+1] <= 2)
    score_report = json.loads(score.read_bytes())
    check(expected == score_report["score_values"] and score_report["score_send_loop"] is None and
          score_report["score_sample_time"] is None, "Conditional score columns")
    return dict(records=len(targets),towns=len(partials),score_cells=sum(map(len,expected.values())),
                wire_bytes=len(actual),wire_sha256=digest(actual))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("original","output","score"):
        cli.add_argument(key,type=Path)
    print(json.dumps(audit(**vars(cli.parse_args())),sort_keys=True))
