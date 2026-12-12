"""Bind implicit standalone-tower orders to independently placed structures on two current maps."""
from argparse import ArgumentParser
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
from literal_inputs_98785 import SOURCE, check, digest, native_row, pinned, read_case
from map_startup_identity import parse_objects
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from snapshot_wire import terrain
from unit_issues_98785 import (
    IMPLICIT, OWNER_FIELDS, OwnerHistory, get_target, identity, iter_frames,
    lifetime_ends, project, timeline,
)
from verify_signed_tracker import frames

UNIT = "TownCannonTowerL3Standalone"
PARENT = "a1772099ca8ec995d74463a4818d9fa6f4ff2386155edc0b4532200dbbe3d007"
CASES = {
    "2b50eb34c9c090401330c699a3a89662bcc24eaab3e10c33a95dd56e04936172":
        (1195277, "7751c274aa96c7b58e89c757eeb89e05f28e5c369e463ec6d51bf172681bd3a9"),
    "33331fd87de2bf36ef45568f5e1a584679fdb6fc34ce4d839aa016f8f34e3ed6":
        (1660748, "d952569f975d31a83e9d12d6b488589044e325ba92871aef62e104ed1859202e"),
}


def placements(path):
    with closing(MPQArchive(path)) as arc:
        objects = read_member(arc,"Objects")
        names = read_member(arc,"(listfile)").decode("utf-8-sig").splitlines()
        for name in names:
            if name.lower().endswith("gamedata\\unitdata.xml"):
                check(not any(item.get("id")==UNIT for item in ET.fromstring(read_member(arc,name))),
                      "Map-local tower override")
    nodes = {int(o.attrib["Id"]):o for o in ET.fromstring(objects).findall("ObjectUnit")}
    plane = terrain(path)
    result = {}
    for i, unit in enumerate(parse_objects(objects)):
        if unit.unit_type!=UNIT:
            continue
        node = nodes[unit.object_id]
        x,y = fixed(unit.x),fixed(unit.y)
        z,remainder = plane.sample(x,y)
        check(float(node.get("Position").split(",")[2])==0 and not remainder,"Unsupported tower elevation")
        result[i,1] = (unit.object_id,(x,y,z),int(node.get("Player")))
    check(len(result)==len({v[1] for v in result.values()})>0,"Overlapping towers")
    return result


def reference(job):
    path, stock = job
    sha = digest(path.read_bytes())
    size, expected_map = CASES[sha]
    p = target_protocol()
    raw,_,_,map_hash = read_case(path,sha,size,BUILD,p)
    check(map_hash==expected_map==digest(stock.read_bytes()),"Wrong stock map")
    with closing(MPQArchive(path)) as arc:
        head = p.decode_replay_header(arc.header["user_data_header"]["content"])
        check(head["m_ngdpRootKey"]["m_data"].hex()==ROOT,"Wrong native root")
        tracker = read_member(arc,"replay.tracker.events")
    physical = list(frames(tracker,p))
    events = [r for r,_,_,_ in physical]
    states,owners = timeline(events),OwnerHistory(events)
    fixed_points = placements(stock)
    live = {}
    for r,prior,offset,size in physical:
        if r["_eventid"]!=1 or r["_gameloop"]!=0 or r["m_unitTypeName"]!=UNIT.encode():
            continue
        key = r["m_unitTagIndex"],r["m_unitTagRecycle"]
        object_id,xyz,team = fixed_points[key]
        check((r["m_x"],r["m_y"])==(xyz[0]//4096,xyz[1]//4096)
              and (r["m_controlPlayerId"],r["m_upkeepPlayerId"])==(team,team),"Tower birth differs")
        check(encode_tracker_events([{**r,"_gameloop":r["_gameloop"]-prior}],p)==tracker[offset:offset+size],
              "Physical birth differs")
        live[key] = (object_id,xyz,team)
    check(live==fixed_points,"Missing tower birth")
    ends = lifetime_ends(events,live)
    aliases = set()
    hits = []
    for i,(r,prev,physical) in enumerate(iter_frames(p,raw)):
        target = get_target(r)
        if not target:
            continue
        tick = r["_gameloop"]
        known = identity(tick,target["m_tag"],states,owners,22)
        if not known:
            continue
        key,name,pair = known
        link = target["m_snapshotUnitLink"]
        aliases.add((link,name))
        if key not in live or name!=UNIT or tick>=ends.get(key,tick+1):
            continue
        object_id,xyz,team = live[key]
        check(pair==tuple(target[k] for k in OWNER_FIELDS)==(team,team)
              and tuple(target["m_snapshotPoint"][k] for k in "xyz")==xyz,"Physical tower point differs")
        check(native_encode([native_row(r,prev,p)])==physical,"Physical command differs")
        implicit = (r["_eventid"]==27 and r["m_abil"] is None and r["m_otherUnit"] is None
                    and r["m_unitGroup"] is None and r["m_vector"] is None and r["m_cmdFlags"]==IMPLICIT[1]
                    and (target["m_targetUnitFlags"],target["m_timer"])==(111,0))
        hits.append(dict(ordinal=i,kind=r["_eventid"],label=link,implicit=implicit,
                         object_id=object_id,xyz=xyz,team=team,frame_sha256=digest(physical)))
    labels = {row["label"] for row in hits}
    check(len(labels)==1 and {n for k,n in aliases if k in labels}=={UNIT},"Unknown or aliased type")
    return sha,dict(stock=map_hash,verified_births=len(live),label=next(iter(labels)),hits=hits)


def generate(a):
    jobs = [(a.cursed,a.cursed_map),(a.volskaya,a.volskaya_map)]
    with ProcessPoolExecutor(max_workers=2) as pool:
        controls = dict(pool.map(reference,jobs))
    check(controls.keys()==CASES.keys() and any(r["implicit"] for c in controls.values() for r in c["hits"]),
          "Missing present-day evidence")
    label, = {v["label"] for v in controls.values()}
    gate, wells = placements(a.gate),placements(a.wells)
    check(gate==wells and digest(a.wells.read_bytes())=="3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e",
          "Different well map")
    mechanics = catalog_files(a.catalogs)[LIBS+"/mapmechanicslib.galaxy"]
    added,details,_ = project(a.source,a.gate,mechanics,a.curve,{UNIT:label},[])
    parent = json.loads(pinned(a.parent/"ordinals.private.json",379817,PARENT))
    check(added and len(parent)==23049 and not set(added).intersection(i for i,t,k in parent),"Missing or overlapping orders")
    for row in added.values():
        tgt = row["m_data"]["TargetUnit"]
        _,xyz,team = gate[divmod(tgt["m_tag"],1<<22)]
        check(tgt["m_snapshotUnitLink"]==label and tuple(tgt["m_snapshotPoint"][k] for k in "xyz")==xyz
              and tuple(tgt[k] for k in OWNER_FIELDS)==(team,team),"Reconstructed placement differs")
    rows = list(added.values())
    p = target_protocol()
    wire = encode_game_events(rows,p)
    native = [native_row(r,rows[j-1]["_gameloop"] if j else 0,p) for j,r in enumerate(rows)]
    check(native_encode(native)==wire and [f.event for f in iter_game_events(wire)]==native and
          [strip(r) for r in p.decode_replay_game_events(wire)]==rows,"Target codecs differ")
    ledger = json.dumps([[i,r["_gameloop"],27] for i,r in added.items()],separators=(",",":")).encode()
    report = dict(source=SOURCE,build=BUILD,root=ROOT,parent_ledger=PARENT,label=label,
                  controls=controls,orders=len(added),standalone_bytes=len(wire),
                  wire_sha256=digest(wire),ledger_sha256=digest(ledger),target_sync_records=0)
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage = Path(tmp)/"inputs"
        stage.mkdir()
        (stage/"game-inputs.private.bin").write_bytes(wire)
        (stage/"ordinals.private.json").write_bytes(ledger)
        (stage/"additions.private.json").write_bytes(json.dumps(details,separators=(",",":")).encode())
        check(not a.output.exists(),"Use a fresh destination")
        stage.rename(a.output)
    return report


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","curve","catalogs","parent","cursed","cursed_map","volskaya","volskaya_map"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--output",required=True,type=Path)
    cli.add_argument("--report",required=True,type=Path)
    a = cli.parse_args()
    result = generate(a)
    a.report.write_bytes((json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
    print(result["orders"],result["label"],result["wire_sha256"])
