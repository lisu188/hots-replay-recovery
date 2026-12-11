"""Rebuild sparse 98858 objective/level statistics from the recorded TEN match timeline."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from decimal import Decimal
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from click_controls_98858 import LIBS, STOCK
from clocked_objective_stats import CAMP, DRAGON, item, project, stat, teams
from encoders import encode_tracker_events
from first_camp_event_order import layout
from literal_inputs_98785 import SOURCE, check, digest
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import EXPECTED, ROOT
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from team_level_frames import project as level_rows
from verify_signed_tracker import frames
from well_resources_98785 import WELLS


HELD_OUT = {
    "24227a6540853e7b2ec21a1b5bcf22708fb4d8aeeb0f0d5ed87ef2a03454e27a",
    "e4ea38615186e82141a1baebee46f3cf27d6613f385754ae24483b74eb0b9ca8",
}
LIBRARY_HASHES = {
    "gamelib.galaxy": "a6384749fbe8f676cbd6ccb9ec1aeac004815d37a8e1c2f8f9f8f176b2bfca09",
    "mapmechanicslib.galaxy": "d49dbde21198963f953efa16c8d8bb6b035d2d8bd8f0d41b5989fecbb4e35b1f",
    "supportlib.galaxy": "b7578aac7284cbc6bed62b2b4fde267615f99bc0e3703fce31a32d5835a55a80",
    "uilib.galaxy": "b4de4a0a747098ea0537bef604cb751664f56e410e16659c5d363ee9c103b132",
}
TOWN = b"TownStructureDeath"
LEVEL = b"LevelUp"
HALLS = {b"TownTownHallL2", b"TownTownHallL3"}


def scripts(directory):
    manifest = json.loads((directory / "members.json").read_bytes())
    check(manifest["root_md5"] == ROOT and manifest["blocked_http_attempts"] == 0, "Wrong script archive")
    members = {v["casc_path"]:v for v in manifest["members"]}
    result = {}
    for name,h in LIBRARY_HASHES.items():
        key = LIBS + "/" + name
        raw = (directory/"members.private"/key).read_bytes()
        check(digest(raw) == members[key]["sha256"] == h and len(raw) == members[key]["bytes"], "Library differs")
        result[name] = raw.decode("utf-8-sig")
    return result


def number(row, field, key):
    value, = (v["m_value"] for v in row[field] if v["m_key"] == key)
    return value


def inspect_recording(path, build, expected):
    check(digest(path.read_bytes()) == expected, "Wrong recording")
    protocol = load_protocol(41810) if build == 41810 else target_protocol()
    with closing(MPQArchive(path)) as arc:
        head = protocol.decode_replay_header(arc.header["user_data_header"]["content"])
        version = head["m_version"]
        check((version["m_build"],version["m_baseBuild"],head["m_dataBuildNum"]) == (build,)*3, "Mixed build")
        if build == 98858:
            check(head["m_ngdpRootKey"]["m_data"].hex() == ROOT, "Wrong content root")
        details = protocol.decode_replay_details(read_member(arc,"replay.details"))
        raw = read_member(arc,"replay.tracker.events")
    return protocol,details,raw


def beacon_tags(package, rows):
    locations = {}
    for i,(center,_,defenders) in enumerate(layout(package),1):
        types = {v[0] for v in defenders}
        kinds = {frozenset({"MercDefenderMeleeKnight","MercDefenderRangedMage"}):b"Bruiser Camp",
                 frozenset({"MercDefenderSiegeGiant"}):b"Siege Camp"}
        locations[center] = i,kinds[frozenset(types)]
    beacons = {(e["m_unitTagIndex"],e["m_unitTagRecycle"]):locations[e["m_x"],e["m_y"]] for e in rows
               if e["_eventid"] == 1 and e["_gameloop"] == 0 and e["m_unitTypeName"] == b"TownMercCampCaptureBeacon"}
    check(len(beacons) == len(set(beacons.values())) == len(locations) == 5, "Ambiguous camp layout")
    return beacons


def town_state(rows, package):
    halls, deaths, towns = {}, {}, {}
    for e in rows:
        tick = e["_gameloop"]
        if e["_eventid"] == 1 and tick == 0 and e["m_unitTypeName"] in HALLS:
            halls[e["m_unitTagIndex"],e["m_unitTagRecycle"]] = (e["m_x"],e["m_y"]),e["m_unitTypeName"]
        if e["_eventid"] == 2:
            info = halls.get((e["m_unitTagIndex"],e["m_unitTagRecycle"]))
            if info is not None:
                check(tick not in deaths, "Simultaneous hall deaths")
                deaths[tick] = info
        if e.get("m_eventName") == b"TownStructureInit":
            xy = tuple(number(e,"m_fixedData",k)//4096 for k in (b"PositionX",b"PositionY"))
            check(tick == 0 and xy not in towns, "Ambiguous town assignment")
            towns[xy] = number(e,"m_intData",b"TownID"),number(e,"m_intData",b"Team")
    check(len(halls) == len(set(halls.values())) == len(towns) == 12, "Invalid opening town count")
    check({pos for pos,_ in halls.values()} == set(towns), "Authored towns disagree with the physical births")
    with closing(MPQArchive(package)) as arc:
        objects = ElementTree.fromstring(read_member(arc,"Objects"))
    authored = [(tuple(int(Decimal(s)) for s in u.get("Position").split(",")[:2]),
                 u.get("UnitType").encode(), int(u.get("Player"))-10) for u in objects.findall("ObjectUnit")
                if u.get("UnitType","").encode() in HALLS]
    check(len(authored) == 12 and set(authored) == {(pos,kind,towns[pos][1]) for pos,kind in halls.values()},
          "Map objects differ from initial hall types, positions or factions")
    return {t:(*towns[pos],typ) for t,(pos,typ) in deaths.items()}


def objectives(path, build, expected, package):
    p,details,raw = inspect_recording(path,build,expected)
    expected_map = "e0a58745837b3b5351015c933560dbffb178d747009d2d57b4153ef425cf7250" if build == 41810 else STOCK
    check(details["m_cacheHandles"][-1][8:].hex() == expected_map, "Different physical map")
    physical = frames(raw,p)
    rows = [r for r,*_ in physical]
    roster = teams(path,p,rows)
    gate, = {r["_gameloop"] for r in rows if r["_eventid"] == 5 and r["m_upgradeTypeName"] == b"GatesAreOpen"}
    projected = project([r for r in rows if r["_eventid"] in (1,2,3,5)],beacon_tags(package,rows),roster,build)
    by_tick = {r["_gameloop"]:r for r in projected}
    levels,level_gap = level_rows(path,p,raw)
    level_it = iter(levels)
    towns = town_state(rows,package)
    seen_towns = set()
    evidence = []
    counts = Counter()
    for ordinal,(source,previous,offset,size) in enumerate(physical):
        name = source.get("m_eventName")
        tick = source["_gameloop"]
        if name in (CAMP,DRAGON):
            candidate = by_tick.pop(tick)
            compare = dict(candidate)
            if build == 41810:
                compare["m_fixedData"] = compare["m_fixedData"][:-1]
        elif name == TOWN:
            town,_,kind = towns[tick]
            check(tick not in seen_towns, "Repeated death statistic")
            seen_towns.add(tick)
            participations = source["m_intData"][1:]
            check(all(v["m_key"] == b"KillingPlayer" for v in participations), "Unknown town fields")
            candidate = stat(tick,TOWN,[item(b"TownID",town),*participations],
                             [item(b"GameTime",(tick-gate)*256)],[item(b"UnitType",kind)])
            compare = dict(candidate)
            if build == 41810:
                compare.update(m_fixedData=None,m_stringData=None)
        elif name == LEVEL and not level_gap and number(source,"m_intData",b"Level") > 1:
            candidate = compare = next(level_it)
        else:
            continue
        check(compare == source, "Source statistic differs at ordinal "+str(ordinal))
        check(encode_tracker_events([{**compare,"_gameloop":tick-previous}],p) == raw[offset:offset+size],
              "Compared statistic differs from the original frame")
        evidence.append((ordinal,candidate))
        counts[name.decode()] += 1
    check(not by_tick and seen_towns == set(towns) and next(level_it,None) is None, "Unused prediction")
    return evidence, dict(build=build,replay=expected,counts=dict(counts),team_clock_gap=level_gap)


def write_result(original, wells, stock, library, output, controls):
    check(not output.exists() and digest(wells.read_bytes()) == WELLS and digest(stock.read_bytes()) == STOCK,
          "Fresh destination and pinned map packages required")
    libs = scripts(library)
    check('"GameTime", libUIUI_gf_HeroesGameTime()' in libs["mapmechanicslib.galaxy"] and
          '"UnitType", (UnitGetType(lv_dyingStructureUnit))' in libs["gamelib.galaxy"] and
          'TimerGetElapsed(libGame_gv_gameTimer)' in libs["uilib.galaxy"], "Missing current producers")
    native = {digest(f.read_bytes()):f for f in controls}
    check(len(controls) == len(native) and native.keys() == EXPECTED.keys() | HELD_OUT, "Control cohort")
    reports = [objectives(path,98858,h,stock)[1] for h,path in sorted(native.items())]
    evidence,report = objectives(original,41810,SOURCE,wells)
    candidates = [r for _,r in evidence if r["m_eventName"] != TOWN]
    ordinals = [i for i,r in evidence if r["m_eventName"] != TOWN]
    partial = [dict(ordinal=i, loop=r["_gameloop"], town_id=number(r,"m_intData",b"TownID"),
                    unit_type=number(r,"m_stringData",b"UnitType").decode(),
                    game_time=number(r,"m_fixedData",b"GameTime"),
                    source_participants=[x["m_value"] for x in r["m_intData"][1:]],
                    target_participants=None) for i,r in evidence if r["m_eventName"] == TOWN]
    check(len(ordinals) == len(set(ordinals)) and min(r["_gameloop"] for r in candidates) > 690,
          "Overlapping tracker prefix")
    check(report["counts"] == {"LevelUp":210,"JungleCampCapture":13,"DragonKnightActivated":4,"TownStructureDeath":6},
          "Incomplete source coverage")
    wire = encode_tracker_events(candidates,target_protocol())
    check([r for r,*_ in frames(wire,target_protocol())] == candidates, "Sparse tracker readback")
    ledger = json.dumps(ordinals,separators=(",",":")).encode()
    towns = (json.dumps(partial,indent=2)+"\n").encode()
    receipt = dict(build=98858,root=ROOT,original=SOURCE,map=WELLS,records=len(candidates),
                   wire_bytes=len(wire),wire_sha256=digest(wire),ordinals_sha256=digest(ledger),
                   partial_towns=len(partial),partial_towns_sha256=digest(towns),
                   source=report,controls=reports,target_timeline_verified=False,
                   town_participants_verified=False,continuous_prefix_extended=False)
    with TemporaryDirectory(dir=output.parent) as temp:
        out = Path(temp)/"out"
        out.mkdir()
        (out/"objectives.private.bin").write_bytes(wire)
        (out/"ordinals.private.json").write_bytes(ledger)
        (out/"town-fields.private.json").write_bytes(towns)
        (out/"receipt.json").write_bytes((json.dumps(receipt,indent=2,sort_keys=True)+"\n").encode())
        out.rename(output)
    return receipt


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("original","wells","stock","library","output"):
        cli.add_argument(key,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    print(json.dumps(write_result(**vars(cli.parse_args()))["source"]))
