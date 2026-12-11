"""Reconstruct implicit TEN fort orders using live, authored fort targets on stock Dragon Shire."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from click_controls_98858 import BUILD, ROOT, LIBS, catalog_files
from command_authored_xy import fixed
from encoders import encode_game_events, encode_tracker_events
from hero_camera_lifetimes import timers
from literal_inputs_98785 import DRAGON_PACKAGE, check, digest, native_row, read_case
from map_startup_identity import parse_objects
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import EXPECTED
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from predict_camp_captures import SOURCE
from target_clicks_98858 import map_binding as wells_binding
from snapshot_wire import terrain
from unit_issues_98785 import (
    IMPLICIT, OWNER_FIELDS, OwnerHistory, get_target, identity, iter_frames,
    lifetime_ends, project, stock_anchors, timeline,
)
from verify_signed_tracker import frames

FORT = "TownTownHallL2"
OLD_LEDGER = "9502352a3c6fda64899c75cbb121773c2cc00f08c5c4cee21d65cac7429b47ba"
ISSUES_LEDGER = "67223fb691f8c23fc366a4f8525a65e90fac0acb7c4f373ab2d8b2f278bab914"
COUNTEREXAMPLE = "23094c5a9e42b543758cef251aa732b3d718852c8c3270af1502bd891f162447"


def coordinates(target):
    return tuple(target["m_snapshotPoint"][axis] for axis in "xyz")


def fort_placements(path):
    with closing(MPQArchive(path)) as arc:
        objects = read_member(arc, "Objects")
    plane = terrain(path)
    units = {int(n.get("Id")): n for n in ET.fromstring(objects).findall("ObjectUnit")}
    places = {}
    for row in parse_objects(objects):
        if row.unit_type != FORT:
            continue
        node = units[row.object_id]
        x, y = fixed(row.x), fixed(row.y)
        height, remainder = plane.sample(x, y)
        check(float(node.get("Position").split(",")[2]) == 0 and not remainder,
              "Fort elevation differs from the terrain")
        places[row.object_id] = (
            (x,y,height), (row.unit_type,int(node.get("Player")),node.get("Scale")))
    check(len(places) == len({xyz for xyz,_ in places.values()}) == 6, "Unexpected fort geometry")
    return places


def reference(args):
    path, stock = args
    h = digest(path.read_bytes())
    p = target_protocol()
    stock_dragon = h in EXPECTED
    size = EXPECTED[h] if stock_dragon else 974659
    check(stock_dragon or h == COUNTEREXAMPLE, "Unknown witness")
    raw, _, _, map_hash = read_case(path, h, size, BUILD, p)
    check((map_hash == DRAGON_PACKAGE) == stock_dragon, "Unexpected map identity")
    with closing(MPQArchive(path)) as arc:
        header = p.decode_replay_header(arc.header["user_data_header"]["content"])
        check(header["m_ngdpRootKey"]["m_data"].hex() == ROOT, "Wrong content root")
        tr = read_member(arc, "replay.tracker.events")
    records = frames(tr, p)
    events = [entry[0] for entry in records]
    states, owners = timeline(events), OwnerHistory(events)
    anchors = stock_anchors(stock, events) if stock_dragon else {}
    forts = {key: xyz for key, (xyz, name) in anchors.items() if name == FORT}
    for r, prev, off, length in records:
        key = r.get("m_unitTagIndex"), r.get("m_unitTagRecycle")
        if key in forts and r["_eventid"] == 1 and r["_gameloop"] == 0:
            check(encode_tracker_events([{**r, "_gameloop": 0 - prev}], p) == tr[off:off+length],
                  "Physical fort placement differs")
    end = lifetime_ends(events, forts)
    updates, signatures, aliases = set(), Counter(), set()
    for r, prev, physical in iter_frames(p, raw):
        tgt = get_target(r)
        if not tgt:
            continue
        tick = r["_gameloop"]
        live = identity(tick, tgt["m_tag"], states, owners, 22)
        if not live or live[2] != tuple(tgt[k] for k in OWNER_FIELDS):
            continue
        key, name, pair = live
        label = tgt["m_snapshotUnitLink"]
        aliases.add((label, name))
        if key not in forts or name != FORT or tick >= end.get(key, tick+1):
            continue
        if r["_eventid"] != 27:
            if coordinates(tgt) == forts[key]:
                updates.add(label)
            continue
        if (r["m_abil"] is None and r["m_otherUnit"] is None and r["m_unitGroup"] is None
                and r["m_vector"] is None and r["m_cmdFlags"] == IMPLICIT[1]
                and (tgt["m_targetUnitFlags"], tgt["m_timer"]) == (111, 0)):
            check(coordinates(tgt) == forts[key], "Live fort coordinate differs from authored XYZ")
            check(native_encode([native_row(r, prev, p)]) == physical, "Native target frame differs")
            signatures[(label, *forts[key], *pair)] += 1
    if stock_dragon:
        check(forts and signatures and len(set(forts.values())) == len(forts), "No distinct fort witnesses")
    return h, updates, signatures, aliases, map_hash


def run(a):
    files = catalog_files(a.catalogs)
    mechanics = files[LIBS+"/mapmechanicslib.galaxy"]
    curves = timers(files[LIBS+"/heroeslib.galaxy"], files[LIBS+"/gamelib.galaxy"])
    binding = wells_binding(a.gate, a.wells, mechanics, a.curve, curves)
    for name in ("t3SyncHeightMap", "Objects"):
        with closing(MPQArchive(a.gate)) as original, closing(MPQArchive(a.wells)) as candidate:
            check(read_member(original, name) == read_member(candidate, name), "Candidate fort layout differs")
    tables = []
    for path in (a.gate, a.wells, a.stock):
        with closing(MPQArchive(path)) as arc:
            root = ET.fromstring(read_member(arc, r"Base.StormData\GameData\UnitData.xml"))
        tables.append([ET.tostring(n) for n in root if n.get("id") == FORT])
    check(tables == [[], [], []], "Unexpected map-local fort definition")
    local, stock_places = fort_placements(a.wells), fort_placements(a.stock)
    check(local.keys() == stock_places.keys() and all(meta == stock_places[k][1]
          for k,(_,meta) in local.items()), "Authored fort ID, type, team or scale differs")
    object_by_local = {pos: k for k,(pos,_) in local.items()}
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases = dict((h, (u, sig, aliases, m)) for h, u, sig, aliases, m
                     in pool.map(reference, [(path, a.stock) for path in a.controls]))
    check(set(cases) == set(EXPECTED) | {COUNTEREXAMPLE}, "Missing or duplicate reference")
    dragons = {h: cases[h] for h in sorted(EXPECTED)}
    native_labels = set().union(*(c[0] for c in dragons.values()))
    check(len(native_labels) == 1, "Ambiguous labelled native target updates")
    label, = native_labels
    check(all({k[0] for k in c[1]} == {label} and {n for link,n in c[2] if link == label} == {FORT}
              for c in dragons.values()), "Stock Dragon link collision")
    alternate_aliases = sorted(n for link, n in cases[COUNTEREXAMPLE][2] if link == label)
    check(FORT in alternate_aliases and "TownTownHallL3" in alternate_aliases,
          "Different off-map counterexample")
    candidates, detail, _ = project(a.source, a.gate, mechanics, a.curve, {FORT: label}, [])
    details = {d["ordinal"]: d for d in detail}
    added, witnesses = {}, {}
    for i, row in candidates.items():
        snap = row["m_data"]["TargetUnit"]
        local_id = object_by_local[coordinates(snap)]
        native_position, (_, team, _) = stock_places[local_id]
        pair = tuple(snap[k] for k in OWNER_FIELDS)
        check(pair == (team, team), "Historical fort snapshot disagrees with authored team")
        key = (label, *native_position, *pair)
        hits = {h: c[1][key] for h, c in dragons.items() if c[1][key]}
        if len(hits) < 2:
            continue
        for held in hits:
            check(any(c[0] == {label} for h, c in dragons.items() if h != held),
                  "No independent target update without held-out issue")
        witnesses[i] = hits
        added[i] = row
    for path, expected in ((a.baseline, OLD_LEDGER), (a.issues, ISSUES_LEDGER)):
        raw = path.read_bytes()
        check(digest(raw) == expected and not added.keys() & {i for i,t,k in json.loads(raw)},
              "Comparison ledger differs or overlaps")
    check(added, "No repeated exact fort targets")
    p = target_protocol()
    rows = list(added.values())
    native = [native_row(r, rows[j-1]["_gameloop"] if j else 0, p) for j,r in enumerate(rows)]
    wire = encode_game_events(rows, p)
    check(native_encode(native) == wire and [f.event for f in iter_game_events(wire)] == native
          and [strip(r) for r in p.decode_replay_game_events(wire)] == rows, "Output encoders or readers differ")
    ledger = json.dumps([[i,r["_gameloop"],r["_eventid"]] for i,r in added.items()], separators=(",",":")).encode()
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage = Path(tmp)/"forts"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(ledger)
        (stage/"additions.private.json").write_bytes(json.dumps([details[i] for i in added], separators=(",",":")).encode())
        check(not a.output.exists(), "Use a fresh output directory")
        stage.rename(a.output)
    return dict(build=BUILD, root=ROOT, source_sha256=SOURCE, map=binding, stock_map=DRAGON_PACKAGE,
                fort_local_definitions=[len(t) for t in tables], candidate_stock_fort_definition_equal=tables[1]==tables[2],
                fort_placement_crosswalk=[dict(object_id=k, team=local[k][1][1],
                historical_layout_xyz=local[k][0], stock_xyz=stock_places[k][0]) for k in sorted(local)],
                label=label, off_map_sha256=COUNTEREXAMPLE, off_map_map=cases[COUNTEREXAMPLE][3],
                off_map_aliases=alternate_aliases, dragons={h:dict(authored_alive_issues=sum(c[1].values()),
                has_independent_update=label in c[0], hit_positions=len({k[1:4] for k in c[1]})) for h,c in dragons.items()},
                source_candidates=len(candidates), additions=len(added), unique_matching_placements=len({
                    coordinates(r["m_data"]["TargetUnit"]) for r in rows}),
                matching_replays_per_order=dict(sorted(Counter(len(w) for w in witnesses.values()).items())),
                standalone_bytes=len(wire), wire_sha256=digest(wire), ledger_sha256=digest(ledger),
                comparison_ledgers=[OLD_LEDGER, ISSUES_LEDGER], verified_target_sync_records=0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","curve","catalogs","stock","baseline","issues"):
        cli.add_argument(name, type=Path)
    cli.add_argument("controls", nargs=6, type=Path)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--report", type=Path, required=True)
    args = cli.parse_args()
    args.report.write_bytes((json.dumps(run(args), indent=2)+"\n").encode())
