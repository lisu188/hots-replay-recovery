"""Verify the detached Slam bytes, source-frame/pointer coordinates and baseline non-overlap."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from command_authored_xy import fixed, get_target
from encoders import encode_game_events
from literal_inputs_98785 import check, pinned
from map_startup_identity import parse_objects
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from terrain_snapshot_height import SyncTerrain


STRONG = {58021, 58044, 58209, 59199, 97678, 97706, 99520}
LINKS = {"HeroAnubarak": 468, "HeroGreymane": 614, "HeroKaelthas": 632,
         "TownMoonwellL2": 299, "TownTownHallL2": 324}


def audit(source, wells, slam, parent):
    p, current = load_protocol(41810), target_protocol()
    pinned(source, 635140, SOURCE)
    pinned(wells, 2240899, "3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e")
    with closing(MPQArchive(source)) as arc:
        raw = read_member(arc, "replay.game.events")
        tracker = list(p.decode_replay_tracker_events(read_member(arc, "replay.tracker.events")))
    with closing(MPQArchive(wells)) as arc:
        objects = parse_objects(read_member(arc, "Objects"))
        plane = SyncTerrain(read_member(arc, "t3SyncHeightMap"))
    states = timeline(tracker)
    by_ordinal, data, results = {}, {}, {}
    seen = defaultdict(lambda: defaultdict(set))
    for branch in ("anchored", "recorded"):
        folder = slam/branch
        idx = (folder/"ordinals.private.json").read_bytes()
        body = (folder/"game-inputs.private.bin").read_bytes()
        rows = list(current.decode_replay_game_events(body))
        ledger = json.loads(idx)
        check(len(ledger) == len(rows) == {"anchored": 7, "recorded": 25}[branch], "Unexpected branch size")
        check([v[0] for v in ledger] == sorted(set(v[0] for v in ledger)), "Duplicated or unordered ordinal")
        for (i, tick, typ), row in zip(ledger, rows):
            check(i not in by_ordinal and (branch == "anchored") == (i in STRONG) and
                  (row["_gameloop"], row["_eventid"]) == (tick, typ) and typ == 27, "Wrong event attribution")
            by_ordinal[i] = branch, {k: v for k,v in row.items() if k != "_bits"}
        results[branch] = dict(rows=len(rows), game_sha256=sha256(body).hexdigest(),
                               ledger_sha256=sha256(idx).hexdigest())
    base = parent.read_bytes()
    baseline = json.loads(base)
    check(len(baseline) == 20843 and len({v[0] for v in baseline}) == 20843 and
          not by_ordinal.keys() & {v[0] for v in baseline}, "Wrong baseline or overlapping source ordinal")
    coords = {}
    for i, (row, previous, frame) in enumerate(iter_frames(p, raw)):
        snap = get_target(row)
        if snap:
            point = tuple(snap["m_snapshotPoint"][k] for k in "xyz")
            seen[row["_gameloop"], snap["m_tag"]][row["_userid"]["m_userId"]].add(point)
        if i not in by_ordinal:
            continue
        uid, tick = row["_userid"]["m_userId"], row["_gameloop"]
        check(row["m_cmdFlags"] == 2097408 and uid == 9 and row["m_abil"] ==
              {"m_abilLink": 261, "m_abilCmdIndex": 0, "m_abilCmdData": None} and
              encode_physical(p, row, previous) == frame, "Wrong original issue")
        index, generation = divmod(snap["m_tag"], 1 << 18)
        transition = at(states[index, generation], tick)
        check(transition[3] and transition[0] < tick, "Target is not strictly live in TEN")
        name = transition[1]
        branch, target = by_ordinal[i]
        rebuilt = {k:v for k,v in row.items() if k != "_bits"}
        rebuilt.update(m_cmdFlags=1048832, m_vector=None, m_data={"TargetUnit": {
            **snap, "m_tag": (index << 22) | generation, "m_snapshotUnitLink": LINKS[name]}})
        check(rebuilt == target and (snap["m_targetUnitFlags"], snap["m_timer"]) == (111, 0) and
              plane.sample(*point[:2]) == (point[2], 0), "Unexpected projected field or terrain height")
        if name.startswith("Town"):
            placement = objects[index]
            check(generation == 1 and (placement.unit_type, fixed(placement.x), fixed(placement.y)) ==
                  (name, point[0], point[1]) and branch == "anchored", "Fixed target differs on actual map")
        else:
            coords[i] = tick, snap["m_tag"], point, uid
        data[i] = rebuilt
    for i, (tick, tag, point, uid) in coords.items():
        other = {p for user, points in seen[tick, tag].items() if user != uid for p in points}
        check((i in STRONG and other == {point}) or (i not in STRONG and not other), "Different peer evidence")
    check(data.keys() == by_ordinal.keys(), "Missing source frame")
    for branch in results:
        ordered = [data[i] for i in sorted(data) if by_ordinal[i][0] == branch]
        check(encode_game_events(ordered, current) == (slam/branch/"game-inputs.private.bin").read_bytes(),
              "Independent encoded stream differs")
    return dict(branches=results, disjoint_from_baseline=len(baseline), checked=len(by_ordinal), overlap=0,
                baseline_ledger_sha256=sha256(base).hexdigest(), source_fields_or_synthetic_sync_added=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "wells", "slam", "parent"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--report", type=Path, required=True)
    args = vars(cli.parse_args())
    report = args.pop("report")
    report.write_text(json.dumps(audit(**args), indent=2) + "\n", encoding="utf-8")
