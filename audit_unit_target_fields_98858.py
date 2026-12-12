"""Cold-read detached 98858 unit-target encodings against the original physical ordinal and tracker."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path

from heroprotocol.decoders import BitPackedDecoder
from literal_inputs_98785 import check, digest, pinned
from match_selections import at, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames
from unit_updates_98858 import json_report


def audit(source, baseline, issue_report, fort_report, fields, stock_updates=None, standalone_orders=None,
          wells=None):
    pinned(source,635140,SOURCE)
    original = load_protocol(41810)
    p = target_protocol()
    kind = p.game_event_types[105][0]
    target_type, = [child for key,child,_ in p.typeinfos[kind][1][0] if key=="m_target"]
    with closing(MPQArchive(source)) as arc:
        game = read_member(arc,"replay.game.events")
        states = timeline(original.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    catalog = json_report(issue_report,10382,"171396339df7890662bf3292140911dd2129b742baf80f877f96cdfe99b2aa54")
    links = {k:v["type_link"] for k,v in catalog["confirmed_source_snapshot_types"].items()}
    links["TownTownHallL2"] = json_report(fort_report,4365,
        "4078f1048a5a383568bf53f1a2c7272e15e4e7a1e59c1fe232dc4a81671ce831")["label"]
    complete = {i for i,t,k in json.loads(pinned(baseline/"ordinals.private.json",369466,
        "92d31dce0089007d29cf57c868fd14adf0a84a654b6e1ffd8aa156d85b6516e8")) if k==105}
    index = (fields/"unit-targets.private.jsonl").read_bytes()
    wire = (fields/"unit-targets.private.bin").read_bytes()
    report = json.loads((fields/"report.json").read_bytes())
    check(bool(wells)==("fractional_hero_fields" in report),"Different fractional height mode")
    additions = Counter()
    if wells:
        import struct
        from collections import defaultdict
        check(standalone_orders,"Need the standalone baseline")
        pinned(wells,2240899,"3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e")
        with closing(MPQArchive(wells)) as arc:
            grid = read_member(arc,"t3SyncHeightMap")
        width,height = struct.unpack_from("<II",grid,8)
        peers = defaultdict(set)
        for event in original.decode_replay_game_events(game):
            point = (event["m_data"].get("TargetUnit") if event["_eventid"]==27 else
                     event["m_target"] if event["_eventid"]==105 else None)
            if point:
                pos = tuple(point["m_snapshotPoint"][k] for k in "xyz")
                peers[event["_gameloop"],point["m_tag"]].add((event["_userid"]["m_userId"],pos))
        prior_index,prior_wire = bytearray(),bytearray()
    if stock_updates:
        refs = json_report(stock_updates,61258,"eb1662dabb48972fcd88b508f50ede1791e697310a931428234089861ea1f078")
        for unit,counts in report["additional_stock_types"].items():
            matches = Counter()
            grounded = Counter()
            for record in refs:
                if record["build"]==98858:
                    for field,total in (("snapshots",matches),("geometries",grounded)):
                        for (name,link,flags,timer),n in record[field]:
                            if name==unit and flags==111 and timer==0:
                                total[link]+=n
            label, = matches
            check(unit not in links and matches[label]==counts["current_labelled_updates"] and
                  grounded[label]==counts["stock_grounded_updates"]>0 and label==counts["type_link"],
                  "Stock updates disagree with published assignment")
            links[unit]=label
    tower = "TownCannonTowerL3Standalone"
    old_index,old_wire = bytearray(),bytearray()
    check(bool(standalone_orders)==("standalone_order_evidence" in report),"Standalone evidence mode differs")
    if standalone_orders:
        from audit_standalone_tower_98858 import shared_target_type
        sha = "2be64883bbbb82b0fe52a44ce77b5cd6aab704ed6bd96ec28eb43073a4eca884"
        ref = json_report(standalone_orders,6793,sha)
        check(stock_updates and shared_target_type(p)==(91,145) and tower not in links
              and all(c["label"]==297 for c in ref["controls"].values()),"Unverified tower link")
        proof = report["standalone_order_evidence"]
        counts = Counter(hit["implicit"] for c in ref["controls"].values() for hit in c["hits"]
                         if hit["kind"]==27 and hit["label"]==297)
        check(counts=={True:11,False:5} and proof==dict(unit=tower,type_link=297,report_sha256=sha,
              named_type=91,native_type=145,grounded_orders=16,implicit_orders=11,recordings=2,
              labelled_updates=0),"Standalone order proof differs")
        links[tower]=297
    entries = iter(map(json.loads,index.splitlines()))
    current = next(entries,None)
    cursor = total = 0
    names = Counter()
    seen_parent = set()
    for i,(row,_,frame) in enumerate(iter_frames(original,game)):
        if row["_eventid"]==105:
            total += 1
        if current is None or i!=current["ordinal"]:
            continue
        tick = row["_gameloop"]
        check(row["_eventid"]==105 and tick==current["loop"] and row["_userid"]["m_userId"]==current["user"]
              and digest(frame)==current["source_frame_sha256"],"Detached record points to different source")
        check(cursor==current["offset"] and 0<current["bits"]<512,"Invalid target boundary")
        n = (current["bits"]+7)//8
        data = wire[cursor:cursor+n]
        decoder = BitPackedDecoder(data,p.typeinfos)
        target = decoder.instance(target_type)
        check(len(data)==n and decoder.used_bits()==current["bits"] and
              (current["bits"]%8==0 or data[-1] >> (current["bits"]%8)==0),"Target size or padding differs")
        src = row["m_target"]
        identity = divmod(src["m_tag"],1<<18)
        state = at(states[identity],tick)
        check(state and state[1]==current["unit"] and state[3],"Source tracker type or lifetime differs")
        expected = dict(src, m_tag=(identity[0]<<22)+identity[1], m_snapshotUnitLink=links[state[1]])
        check(target==expected and current["parent_has_complete_input"]==(i in complete),
              "Physical source and reconstructed target differ")
        if i in complete:
            seen_parent.add(i)
        added = False
        if wells and state[1].startswith("Hero"):
            x,y,z = [src["m_snapshotPoint"][k] for k in "xyz"]
            left,dx = divmod(x,4096)
            top,dy = divmod(y,4096)
            check(0<=left<width-1 and 0<=top<height-1,"Hero outside map")
            rows = []
            for v in (top,top+1):
                a,b = struct.unpack_from("<HxxH",grid,64+(v*width+left)*4)
                rows.append((4096-dx)*a*16+dx*b*16)
            rem = ((4096-dy)*rows[0]+dy*rows[1])%(4096**2)
            if rem:
                others = {q for u,q in peers[tick,src["m_tag"]] if u!=current["user"]}
                height_xy = ((4096-dy)*(rows[0]>>12)+dy*(rows[1]>>12))>>12
                check(others=={(x,y,z)} and height_xy==z and i not in complete and state[0]<tick and
                      (src["m_targetUnitFlags"],src["m_timer"])==(111,0) and
                      state[2]==src["m_snapshotControlPlayerId"]==src["m_snapshotUpkeepPlayerId"],
                      "Uncorroborated fractional hero target")
                additions[state[1]]+=1
                added = True
        if wells and not added:
            prior_index.extend(json.dumps(dict(current,offset=len(prior_wire)),separators=(",",":"),
                                          sort_keys=True).encode()+b"\n")
            prior_wire.extend(data)
        if standalone_orders and not added:
            if state[1]==tower:
                check(state[0]<tick and src["m_snapshotUnitLink"]==534 and i not in complete
                      and state[2]==src["m_snapshotControlPlayerId"]==src["m_snapshotUpkeepPlayerId"]
                      and (src["m_targetUnitFlags"],src["m_timer"])==(111,0),"Tower target differs")
            else:
                prior = dict(current,offset=len(old_wire))
                old_index.extend(json.dumps(prior,separators=(",",":"),sort_keys=True).encode()+b"\n")
                old_wire.extend(data)
        names[state[1]]+=1
        cursor+=n
        current=next(entries,None)
    check(current is None and cursor==len(wire) and seen_parent==complete and total==10851,
          "Truncated or out-of-order accounting")
    check(names==report["admitted"] and names.total()==report["target_fields"]
          and names.total()+sum(report["withheld"].values())==total and report["complete_inputs_added"]==0
          and report["index_sha256"]==digest(index) and report["wire_sha256"]==digest(wire)
          and report["outside_parent"]==names.total()-len(seen_parent),"Detached receipt mismatch")
    if wells:
        check(additions and additions==report["fractional_hero_fields"] and len(prior_index)==454518
              and len(prior_wire)==42700
              and digest(prior_index)=="f5678b32eafce769e75218b39cacbda75f08f2d13c8c84bbeca2a47b31195bd3"
              and digest(prior_wire)=="efc1f10538066c316b9b4ba805f59cd2162a3feaa069a10f9dca118b572e6a91",
              "The 2,135-field baseline changed")
    if standalone_orders:
        check(names[tower]==78 and names.total()==2135+additions.total() and len(old_index)==436888 and len(old_wire)==41140
              and digest(old_index)=="b7e624aeefd85599cffe230e0331af2be736908442f959cf546f5ad178448a94"
              and digest(old_wire)=="d85f2c29e6cb36b347c980bc8f29a6a77336cdf9357831ae853223e454b73fb1",
              "The 2,057 original fields or their ordinal ledger changed")
    return dict(detached_fields=names.total(), new_fields=names.total()-len(seen_parent), wire_bytes=len(wire),
                historical_unit_types=len(names), complete_inputs_added=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("source","baseline","issue_report","fort_report","fields"):
        cli.add_argument(key,type=Path)
    cli.add_argument("--stock-updates",type=Path)
    cli.add_argument("--standalone-orders",type=Path)
    cli.add_argument("--wells",type=Path,help="Verify peer-supported fractional hero fields against this map")
    print(json.dumps(audit(**vars(cli.parse_args()))))
