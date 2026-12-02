"""Compare physical healing-well and town-hall lifetimes on Dragon Shire."""

import argparse
from collections import Counter
from contextlib import closing
from decimal import Decimal
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from encoders import encode_game_events, encode_tracker_events
from literal_inputs_98785 import ROOT_KEY, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol

PARENT = "7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79"
NATIVE = {
    "43fcbbf825cfa696a3247895f0076dd86dfd0d0c5d0bdccea9966b043a0a4093": 1235078,
    "52ce5ee255383b6d7c36919d2bc0cded5a6b0a785b8149aa4bcee7c3b03ee734": 1081143,
    "5cb124138d8570dc016bb7d40bd8b9b7735b3e9e1e1526b1c37969fba3491436": 1454835,
    "9c4428f2fee3e1195a40001a52c77efde024220353e977b14c9064d5cff5c1aa": 1351155,
}
WELLS = ("TownMoonwellL2", "TownMoonwellL3")
HALLS = ("TownTownHallL2", "TownTownHallL3")


def town_layout(parent):
    pinned(parent, 2226033, PARENT)
    with closing(MPQArchive(parent)) as a:
        objects, regions, script = (read_member(a, n) for n in ("Objects", "Regions", "MapScript.galaxy"))
    bounds = {}
    for r in ET.fromstring(regions).findall("region"):
        rr = r.findall("shape")
        if len(rr) == 1 and rr[0].get("type") == "rect":
            bounds[int(r.get("id"))] = tuple(map(Decimal, rr[0].find("quad").get("value").split(",")))
    begin = script.index(b"bool gt_HookupTownData_Func (bool testConds, bool runActions) {")
    block = script[begin : script.index(b"return true;", script.index(b"lv_lane = 1;", begin))]
    towns = re.findall(
        rb"\.lv_owner = libCore_gv_cOMPUTER_Team(Order|Chaos);\s+libGame_gv_townTownData\[lv_town\]\.lv_townRegion = RegionFromId\((\d+)\);",
        block,
    )
    check(len(towns) == 12, "Unexpected town wiring")
    placements = {}
    for obj in ET.fromstring(objects).iter("ObjectUnit"):
        name = obj.get("UnitType")
        if name not in WELLS + HALLS:
            continue
        x, y, _ = map(Decimal, obj.get("Position").split(","))
        team = int(obj.get("Player"))
        inside = [
            (idx, rid)
            for idx, (side, rid) in enumerate(towns, 1)
            if (11 if side == b"Order" else 12) == team
            for l, b, r, t in [bounds[int(rid)]]
            if l < x < r and b < y < t
        ]
        check(len(inside) == 1, "Placement crosses a town boundary")
        town, rid = inside[0]
        key = (name, team, int(x), int(y))
        check(key not in placements, "Duplicate placement")
        placements[key] = (town, int(rid), int(obj.get("Id")))
    check(len(placements) == 24, "Opening structures differ")
    return placements


def frame(r, encoder, protocol, delta, raw):
    check(encoder([dict(r, _gameloop=delta)], protocol) == raw, "Physical replay frame differs")


def scan(path, build, placements=None):
    h = digest(path.read_bytes())
    pinned(path, 635140 if build == 41810 else NATIVE[h], SOURCE if build == 41810 else h)
    p = load_protocol(41810) if build == 41810 else target_protocol()
    with closing(MPQArchive(path)) as a:
        header = p.decode_replay_header(a.header["user_data_header"]["content"])
        check(
            header["m_version"]["m_build"]
            == header["m_version"]["m_baseBuild"]
            == header["m_dataBuildNum"]
            == build
            and (build == 41810 or header["m_ngdpRootKey"]["m_data"].hex() == ROOT_KEY),
            "Different native build",
        )
        if build == 41810:
            check(
                p.decode_replay_details(read_member(a, "replay.details"))["m_title"] == b"Dragon Shire",
                "Unexpected source map",
            )
        else:
            desc = p.decode_replay_initdata(read_member(a, "replay.initData"))["m_syncLobbyState"][
                "m_gameDescription"
            ]
            check(
                (desc["m_mapFileSyncChecksum"], desc["m_modFileSyncChecksum"]) == (886294905, 2205785326),
                "Different native map",
            )
        tr = read_member(a, "replay.tracker.events")
        game = read_member(a, "replay.game.events") if build == 41810 else None
    generations = {}
    structures = {}
    town_stats = {}
    latest = 0
    offset = previous = 0
    for i, r in enumerate(p.decode_replay_tracker_events(tr)):
        n, rest = divmod(r["_bits"], 8)
        k, t = r["_eventid"], r["_gameloop"]
        check(n > 0 and not rest, "Invalid tracker boundary")
        key = r.get("m_unitTagIndex"), r.get("m_unitTagRecycle")
        if r.get("m_eventName") == b"TownStructureInit" and placements:
            data = {x["m_key"]: x["m_value"] for x in r["m_intData"] + r["m_fixedData"]}
            town_stats[data[b"TownID"]] = (
                data[b"Team"],
                data[b"PositionX"] // 4096,
                data[b"PositionY"] // 4096,
            )
            frame(r, encode_tracker_events, p, t - previous, tr[offset : offset + n])
        if k == 1:
            name, owner = r["m_unitTypeName"].decode(), r["m_controlPlayerId"]
            generations[key] = (name, owner)
            if name in WELLS + HALLS:
                check(
                    t == 0 and key not in structures and owner == r["m_upkeepPlayerId"],
                    "Unexpected starting structure",
                )
                loc = (name, owner, r["m_x"], r["m_y"])
                town, region, obj = placements[loc] if placements else (None, None, None)
                structures[key] = dict(
                    tag=list(key),
                    unit=name,
                    team_owner=owner,
                    xy=list(loc[-2:]),
                    town=town,
                    region=region,
                    object_id=obj,
                    death=None,
                )
                frame(r, encode_tracker_events, p, t - previous, tr[offset : offset + n])
        if k == 2 and key in structures:
            s = structures[key]
            check(
                s["death"] is None and s["xy"] == [r["m_x"], r["m_y"]],
                "Structure generation/position differs",
            )
            killer = (r["m_killerUnitTagIndex"], r["m_killerUnitTagRecycle"])
            s["death"] = dict(
                ordinal=i,
                loop=t,
                credited_player=r["m_killerPlayerId"],
                killer_type=generations.get(killer, (None,))[0],
                killer_tag=list(killer),
            )
            frame(r, encode_tracker_events, p, t - previous, tr[offset : offset + n])
        if k in (3, 4, 6, 12) and key in structures:
            raise ValueError("Unexpected structure ownership, type or revival")
        previous = latest = t
        offset += n
    check(offset == len(tr), "Incomplete tracker bytes")
    by_kind = Counter(s["unit"] for s in structures.values())
    wells = [s for s in structures.values() if s["unit"] in WELLS]
    halls = [s for s in structures.values() if s["unit"] in HALLS]
    summary = dict(
        sha256=h,
        build=build,
        opening_types=dict(sorted(by_kind.items())),
        wells_lost=sum(s["death"] is not None for s in wells),
        same_owner_hall_died_on_same_loop=sum(
            bool(
                s["death"]
                and any(
                    q["team_owner"] == s["team_owner"]
                    and q["death"]
                    and q["death"]["loop"] == s["death"]["loop"]
                    for q in halls
                )
            )
            for s in wells
        ),
    )
    if build != 41810:
        return summary
    check(
        all(by_kind[name] == 6 for name in WELLS + HALLS) and len(town_stats) == 12,
        "Source town count differs",
    )
    report = []
    for s in sorted(wells, key=lambda v: v["town"]):
        (hall,) = (q for q in halls if q["town"] == s["town"])
        check(
            town_stats[hall["town"]] == (hall["team_owner"] - 10, *hall["xy"]),
            "Town register and native hall stat differ",
        )
        report.append(dict(town=s["town"], region=s["region"], well=s, hall=hall))
    issues = []
    previous = offset = 0
    for i, r in enumerate(p.decode_replay_game_events(game)):
        n, rest = divmod(r["_bits"], 8)
        t = r["_gameloop"]
        check(n and not rest, "Invalid game frame")
        if (
            r["_eventid"] == 27
            and r["_userid"]["m_userId"] == 9
            and (r["m_abil"] or {}).get("m_abilLink") == 261
        ):
            snap = r["m_data"].get("TargetUnit")
            if snap and (s := structures.get(divmod(snap["m_tag"], 1 << 18))) and s["unit"] in WELLS:
                check(
                    s["death"]
                    and t < s["death"]["loop"]
                    and s["xy"] == [snap["m_snapshotPoint"][k] // 4096 for k in "xy"],
                    "Well generation/snapshot differs",
                )
                issues.append(dict(ordinal=i, loop=t, tag=s["tag"], town=s["town"]))
                frame(r, encode_game_events, p, t - previous, game[offset : offset + n])
        previous = t
        offset += n
    check(
        offset == len(game) and [r["ordinal"] for r in issues] == [58021, 58044, 58209],
        "Different original command evidence",
    )
    summary.update(towns=report, sonya_well_issues=issues, last_tracker_loop=latest)
    return summary


def generate(source, parent, controls):
    paths = {digest(p.read_bytes()): p for p in controls}
    check(
        len(paths) == len(controls) == 4 and paths.keys() == NATIVE.keys(),
        "Wrong current Dragon Shire controls",
    )
    return dict(
        map_sha256=PARENT,
        source=scan(source, 41810, town_layout(parent)),
        current=[scan(paths[h], 98785) for h in sorted(paths)],
        target_sync_verified=0,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("parent", type=Path)
    cli.add_argument("controls", nargs="+", type=Path)
    print(json.dumps(generate(**vars(cli.parse_args())), indent=2))
