"""Recover detached m_target fields of TEN's unit-update records on the historical geometry."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from audit_native_game_fidelity import _anonymous
from click_controls_98858 import BUILD, ROOT
from encoders import BitPackedEncoder
from heroprotocol.decoders import BitPackedDecoder
from literal_inputs_98785 import check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import PROFILE, _Reader, _Writer, _profile
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames
from unit_updates_98858 import geometry, json_report, reconstruct

BASE_WIRE = (214133, "a5c17f6d53841c4eebb967df3a50c3b7f9225224ec6e79cee29d6682bbc11e1a")
BASE_INDEX = (369466, "92d31dce0089007d29cf57c868fd14adf0a84a654b6e1ffd8aa156d85b6516e8")
# New physical fixtures are independent of the controls used to select units and links.
CONTROLS = {
    "33331fd87de2bf36ef45568f5e1a584679fdb6fc34ce4d839aa016f8f34e3ed6": 1660748,
    "49512a2218341ad2c3586e261c6a00622293d42f8cf44829e732bef55e921852": 903779,
    "c1c4b10e93a708db1cb2b337c08750a3406f0e979f9d48b1ee01bb4a75324335": 896307,
}


def compact(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True).encode()


class TargetField:
    def __init__(self):
        self.p = target_protocol()
        outer, _ = self.p.game_event_types[105]
        fields = self.p.typeinfos[outer][1][0]
        check([name for name, _, _ in fields] == ["m_sequence", "m_target"], "Wrong named update")
        self.target = fields[1][1]
        self.records, roots = _profile(PROFILE)
        self.seq, self.native_target = self.records[roots[105]]["field_types"]

    def encode(self, snap):
        value = _anonymous(snap, self.p.typeinfos, self.target)
        recovered = _Writer(self.records)
        recovered.write(value, self.native_target)
        named = BitPackedEncoder(self.p.typeinfos)
        named.instance(self.target, snap)
        wire = named.getvalue()
        decoded = BitPackedDecoder(wire, self.p.typeinfos)
        check(decoded.instance(self.target) == snap and decoded.used_bits() == recovered.bit
              and bytes(recovered.raw) == wire, "Target field codec disagreement")
        return wire, recovered.bit, value

    def control(self, path, sha):
        pinned(path, CONTROLS[sha], sha)
        with closing(MPQArchive(path)) as arc:
            head = self.p.decode_replay_header(arc.header["user_data_header"]["content"])
            version = head["m_version"]
            check((version["m_build"], version["m_baseBuild"], head["m_dataBuildNum"]) == (BUILD,)*3
                  and head["m_ngdpRootKey"]["m_data"].hex() == ROOT, "Wrong native control")
            raw = read_member(arc, "replay.game.events")
        links = Counter()
        shapes = Counter()
        for row, previous, frame in iter_frames(self.p, raw):
            if row["_eventid"] != 105:
                continue
            snap = row["m_target"]
            reader = _Reader(frame, self.records)
            check(reader.read(50).value == row["_gameloop"] - previous
                  and reader.read(890) == (row["_userid"]["m_userId"],) and reader.read(138) == 105
                  and reader.read(self.seq) == row["m_sequence"], "Physical event differs")
            start = reader.bit
            _, bits, anonymous = self.encode(snap)
            check(reader.read(self.native_target) == anonymous and reader.bit-start == bits,
                  "Physical target differs")
            reader.align()
            check(reader.bit == len(frame)*8 and encode_physical(self.p, row, previous) == frame,
                  "Physical frame differs")
            links[snap["m_snapshotUnitLink"]] += 1
            shapes[bits] += 1
        check(bool(shapes), "Empty native control")
        return dict(frames=sum(shapes.values()), bits=shapes, links=links)


def stock_links(path):
    refs = json_report(path,61258,"eb1662dabb48972fcd88b508f50ede1791e697310a931428234089861ea1f078")
    current = [r for r in refs if r["build"]==BUILD]
    check(len(current)==len({r["sha256"] for r in current})==17,"Wrong unit-update controls")
    # Require both a live tracker identity and a stock map position for the same tuple.
    grounded = {tuple(key) for r in current for key,n in r["geometries"] if n and key[2:]==[111,0]}
    observed = [key for r in current for key,n in r["snapshots"] if n]
    result = {}
    for role in sorted(grounded):
        name,link,_,_ = role
        if {k[1] for k in observed if k[0]==name}!={link} or {k[0] for k in observed if k[1]==link}!={name}:
            continue
        counts = [sum(n for k,n in r["snapshots"] if tuple(k)==role) for r in current]
        result[name] = dict(type_link=link,current_labelled_updates=sum(counts),
                            current_recordings=sum(bool(n) for n in counts),
                            stock_grounded_updates=sum(n for r in current for k,n in r["geometries"] if tuple(k)==role))
    return result


TOWER = "TownCannonTowerL3Standalone"
ORDER_PROOF = (6793,"2be64883bbbb82b0fe52a44ce77b5cd6aab704ed6bd96ec28eb43073a4eca884")


def order_proof(path,p):
    from audit_standalone_tower_98858 import shared_target_type
    named,native = shared_target_type(p)
    evidence = json_report(path,*ORDER_PROOF)
    controls = evidence["controls"]
    hits = [r for c in controls.values() for r in c["hits"]]
    implicit = [sum(r["implicit"] for r in c["hits"]) for c in controls.values()]
    check((named,native)==(91,145) and evidence["build"]==BUILD and evidence["root"]==ROOT
          and evidence["source"]==SOURCE and evidence["orders"]==2 and evidence["label"]==297
          and sorted(implicit)==[5,6] and len(hits)==16 and all(r["kind"]==27 and r["label"]==297 for r in hits),
          "Unexpected physical order evidence")
    return dict(unit=TOWER,type_link=297,report_sha256=ORDER_PROOF[1],named_type=named,native_type=native,
                grounded_orders=len(hits),implicit_orders=sum(implicit),recordings=len(controls),
                labelled_updates=0)


def tower_field(row,geo,proof):
    from unit_issues_98785 import OWNER_FIELDS
    src = row["m_target"]
    key = divmod(src["m_tag"],1<<18)
    owners,_,_,_,_,fixed,ends,_,cut,_ = geo
    item = fixed.get(key)
    if not item or item[0]!=TOWER:
        return None
    _,xyz,pair = item
    tick = row["_gameloop"]
    live,reason = owners.lookup(src["m_tag"],tick,18)
    check(0<tick<=cut and tick<ends.get(key,cut+1) and live==pair and reason=="alive",
          "Standalone placement lifetime or ownership differs")
    expected = dict(m_targetUnitFlags=111,m_timer=0,m_tag=src["m_tag"],m_snapshotUnitLink=534,
                    **dict(zip(OWNER_FIELDS,pair)),m_snapshotPoint=dict(zip("xyz",xyz)))
    check(src==expected,"Original standalone target differs from the placed tower")
    return dict(expected,m_snapshotUnitLink=proof["type_link"],m_tag=(key[0]<<22)+key[1])


def fractional_field(row, geo, links, witnesses):
    """Keep the original point only when another user and the height grid agree."""
    from slam_height_controls_98858 import heights
    from unit_updates_98858 import at, components, OWNER_FIELDS, pack
    owners,peers,old_links,reverse,selections,_,_,heroes,cut,plane = geo
    src = row["m_target"]
    key = components(src["m_tag"],18)
    tick,user = row["_gameloop"],row["_userid"]["m_userId"]
    name,pair,predicted,physical = heroes[key]
    life = at(predicted,tick)
    points = {pt for u,items in peers[key,tick].items() if u!=user for pt in items}
    check(tick<=cut and life and life==at(physical,tick) and life[0]<tick and life[1] and len(points)==1,
          "Different source position or lifetime")
    (x,y,z), = points
    if not (0<=x<(plane.width-1)*4096 and 0<=y<(plane.height-1)*4096):
        return None
    xy,base,yx,rem = heights(plane,x,y)
    if not rem or xy!=z or name not in links or not witnesses[name]["current_labelled_updates"]:
        return None
    label = src["m_snapshotUnitLink"]
    owner,status = owners.lookup(src["m_tag"],tick,18)
    if (old_links[name]!={label} or selections[name]!={label} or reverse[label]!={name}
            or owner!=pair or status not in ("alive","revived")):
        return None
    if src!=dict(m_targetUnitFlags=111,m_timer=0,m_tag=pack(*key,18),m_snapshotUnitLink=label,
                 **dict(zip(OWNER_FIELDS,pair)),m_snapshotPoint=dict(x=x,y=y,z=z)):
        return None
    return name,dict(src,m_tag=pack(*key,22),m_snapshotUnitLink=links[name])


def project(a):
    field = TargetField()
    extra_orders = getattr(a,"standalone_orders",None)
    proof = order_proof(extra_orders,field.p) if extra_orders else None
    fractional = getattr(a,"fractional",False)
    if fractional:
        check(proof,"Fractional heights require the full standalone baseline")
    additional = Counter()
    if proof:
        from standalone_tower_98858 import placements
        check(a.stock_updates and placements(a.gate)==placements(a.wells),"Need stock evidence and identical towers")
    ctrl = {}
    for path in a.controls:
        sha = digest(path.read_bytes())
        check(sha in CONTROLS and sha not in ctrl, "Unexpected or duplicate control")
        ctrl[sha] = field.control(path, sha)
    check(set(ctrl) == set(CONTROLS), "Incomplete held-out control set")
    previous = json_report(a.update_report, 11466, "c39c4c36b3f5bd52471eb6376a22699659919f2fd4245a64efdacdeb3fd5ce68")
    issues = json_report(a.issue_report, 10382, "171396339df7890662bf3292140911dd2129b742baf80f877f96cdfe99b2aa54")
    fort = json_report(a.fort_report, 4365, "4078f1048a5a383568bf53f1a2c7272e15e4e7a1e59c1fe232dc4a81671ce831")
    links = {k:v["type_link"] for k,v in issues["confirmed_source_snapshot_types"].items()}
    links["TownTownHallL2"] = fort["label"]
    extra = {}
    if a.stock_updates:
        for name,stats in stock_links(a.stock_updates).items():
            if name in links:
                check(links[name]==stats["type_link"], "Stock type contradicts an earlier link")
                continue
            links[name] = stats["type_link"]
            previous["snapshot_witnesses"][name] = stats
            extra[name] = stats
    wire = pinned(a.baseline/"game-inputs.private.bin", *BASE_WIRE)
    index = json.loads(pinned(a.baseline/"ordinals.private.json", *BASE_INDEX))
    parent = {}
    for (i,t,k), row in zip(index, field.p.decode_replay_game_events(wire), strict=True):
        check((t,k) == (row["_gameloop"],row["_eventid"]), "Parent index mismatch")
        if k == 105:
            parent[i] = row["m_target"]
    binding, geo = geometry(a.source, a.gate, a.wells, a.curve, a.catalogs)
    check(binding == previous["map"], "Historical map binding differs")
    with closing(MPQArchive(a.source)) as arc:
        raw = read_member(arc, "replay.game.events")
    old = load_protocol(41810)
    excluded, admitted = Counter(), Counter()
    seen_parent = set()
    index, payload = bytearray(), bytearray()
    for i, (row, prev, frame) in enumerate(iter_frames(old, raw)):
        if row["_eventid"] != 105:
            continue
        name, snap = reconstruct(row, geo, links, previous["snapshot_witnesses"])
        if fractional and name=="hero_terrain":
            result = fractional_field(row,geo,links,previous["snapshot_witnesses"])
            if result:
                check(snap is None and i not in parent and encode_physical(old,row,prev)==frame,
                      "Overlap or different historical physical update")
                name,snap = result
                additional[name]+=1
        if proof:
            tower = tower_field(row,geo,proof)
            if tower is not None:
                check(snap is None and i not in parent and encode_physical(old,row,prev)==frame,
                      "Overlap or different historical physical tower update")
                name,snap = TOWER,tower
        if snap is None:
            excluded[name] += 1
            continue
        data, bits, _ = field.encode(snap)
        if i in parent:
            check(parent[i] == snap, "Contradicts previously reconstructed complete input")
            seen_parent.add(i)
        entry = dict(ordinal=i, loop=row["_gameloop"], user=row["_userid"]["m_userId"],
                     source_frame_sha256=digest(frame), unit=name, offset=len(payload), bits=bits,
                     parent_has_complete_input=i in parent)
        index.extend(compact(entry) + b"\n")
        payload.extend(data)
        admitted[name] += 1
    total = sum(admitted.values())
    check(seen_parent == set(parent) and total + sum(excluded.values()) == 10851, "Incomplete accounting")
    report = dict(build=BUILD, root=ROOT, source=SOURCE, source_updates=10851, target_fields=total,
                  parent_complete=len(parent), outside_parent=total-len(parent), complete_inputs_added=0,
                  admitted=admitted, withheld=excluded, controls=ctrl, baseline_wire=BASE_WIRE[1],
                  index_sha256=digest(index), wire_sha256=digest(payload), wire_bytes=len(payload))
    if a.stock_updates:
        report["additional_stock_types"] = {name:v for name,v in extra.items() if admitted[name]}
    if proof:
        check(admitted[TOWER]==78 and total==2135+sum(additional.values()),"Unexpected standalone field coverage")
        report["standalone_order_evidence"] = proof
    if fractional:
        check(additional,"No corroborated fractional heights")
        report["fractional_hero_fields"] = additional
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage = Path(tmp)/"fields"
        stage.mkdir()
        (stage/"unit-targets.private.bin").write_bytes(payload)
        (stage/"unit-targets.private.jsonl").write_bytes(index)
        (stage/"report.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
        check(not a.output.exists(), "Use a fresh destination")
        stage.rename(a.output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("source","gate","wells","curve","catalogs","baseline","issue_report","fort_report","update_report"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--controls", type=Path, nargs=3, required=True)
    cli.add_argument("--stock-updates", type=Path, help="Pinned live and grounded update measurements")
    cli.add_argument("--standalone-orders",type=Path, help="Pinned type-27 order evidence for shared target fields")
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--fractional",action="store_true",help="Require peer position and fixed-point ground")
    project(cli.parse_args())
