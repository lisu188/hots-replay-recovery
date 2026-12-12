"""Attribute uninterrupted point series after explicit orders, with or without a close."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path

from anchored_closes_98858 import read_parent
from bounded_aim_98858 import boundary, clear_history
from bounded_point_sequences_98858 import delta_rows
from command_descriptor_history_98858 import descriptor, receipt
from encoders import encode_game_events
from fractional_slam_98858 import report_file
from hero_camera_lifetimes import recorded_histories
from hero_snapshot_orders_98858 import selected_orders
from input_revive_windows_98858 import windows
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from match_selections import timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode, iter_game_events
from opening_birth_wire import target_protocol
from paired_point_starts_98858 import FAMILY, LEGACY, history
from point_sessions_98785 import strip
from point_sessions_98858 import verify_map
from repair_r8_command_sequences import encode_physical
from snapshot_wire import terrain
from spaced_points_98858 import actor, verify_points
from two_loop_aim_98858 import DESCRIPTORS

BASE = (277779,"d4504199686dd8d6ae110b172c2a1b223cbf33da93c37c700918fc19d33d6fbe")
INDEX = (439020,"bcfee54f83957988cda246001e54d65ea5048d72234060e9476df7598c4a2452")
CONTROL = "3788cb11aa90d87f8cc5f276aec22f3a2f4f1e2ec6da1c5742bb3cbec94eac42"


def calibration(data):
    support = {}
    for form in ("P","U"):
        for suffix in ("closed","interrupted"):
            totals = Counter()
            maximum = 0
            for group in data["summary"].values():
                for gap in range(4):
                    r = group.get(f"after_explicit_{form}_{gap}_{suffix}",{})
                    maximum = max(maximum,r.get("max_points",0))
                    totals.update(r)
            check(totals["points"] and totals["explicit_next"]
                  and not any(totals[k] for k in ("absent_point","wrong_point","wrong_close")),
                  "Missing or conflicting control")
            closes = totals["windows"]-totals["absent_close"] if suffix == "closed" else 0
            support[form+"_"+suffix] = dict(windows=totals["windows"],points=totals["points"],
                                            closes=closes,max_points=maximum)
    return support


def explicit_prefix(items,j,uses,high):
    if not j or items[j-1][1].get("m_state") == 0 or not clear_history(items,j):
        return None
    before = j-1
    while items[before][1].get("m_state") != 0:
        before -= 1
    for pos in range(before+1,j):
        _,event = items[pos]
        if event["_eventid"] == 103:
            key = event["m_sequence"]
            if uses[key] != 2 or key <= high[pos-1]:
                return None
    return before


def windows_for_user(items,parent):
    high,uses,tracks = [0],Counter(),defaultdict(list)
    for n,r in items:
        key = r.get("m_sequence") if r["_eventid"] in FAMILY else None
        if key:
            uses[key] += 1
        high.append(max(high[-1],key or 0))
        if n in parent and parent[n]["_eventid"] in FAMILY:
            tracks[parent[n]["m_sequence"]].append(n)
    for j,(i,r) in enumerate(items):
        if (i not in parent or r["_eventid"] != 27 or descriptor(r) != LEGACY
                or next(iter(r["m_data"])) not in ("TargetPoint","TargetUnit")):
            continue
        key = r["m_sequence"]
        if not key or key <= high[j] or uses[key] != 1:
            continue
        start = explicit_prefix(items,j,uses,high)
        if start is None:
            continue
        c = j+1
        while c < len(items) and items[c][1]["_eventid"] == 104 and items[c][1]["m_sequence"] is None:
            c += 1
        if c == j+1 or c == len(items):
            continue
        z,after = items[c]
        closed = after.get("m_state") == 0 and after["m_sequence"] is None
        if closed:
            if z in parent:
                continue
            end = boundary(items,c,uses,key)
            if end is None:
                continue
        else:
            if (after["_eventid"] != 27 or after["m_abil"] is None or after["m_cmdFlags"] not in (256,2097408)
                    or after["m_sequence"] != key+1 or uses[key+1] != 1 or z not in parent):
                continue
            z,end = None,c
        b,next_event = items[end]
        if next_event["_eventid"] == 27:
            if tracks[key+1] and tracks[key+1][0] != b:
                continue
            check(b not in parent or parent[b]["m_sequence"] == key+1,"Wrong next key")
        elif tracks[key+1]:
            continue
        updates = [idx for idx,_ in items[j+1:c]]
        missing = [idx for idx in updates if idx not in parent]
        if not missing and not closed:
            continue
        if tracks[key] != [i]+[idx for idx in updates if idx in parent]:
            continue
        for idx,event in items[j+1:c]:
            check(idx not in parent or parent[idx] == dict(event,m_sequence=key),"Changed prior update")
        yield items[start:end+1],items[j:c+int(closed)],[i,z,b,key,key+1,updates,missing]


def source_point(row,mapped):
    data = row["m_data"]
    if "TargetUnit" in data:
        src = data["TargetUnit"]
        idx,gen = divmod(src["m_tag"],1<<18)
        link = {739:468,75:112}.get(src["m_snapshotUnitLink"])
        check(link and (src["m_targetUnitFlags"],src["m_timer"]) == (111,0),"Unexpected unit")
        data = {"TargetUnit":dict(src,m_snapshotUnitLink=link,m_tag=(idx<<22)|gen)}
        point = src["m_snapshotPoint"]
    else:
        point = data["TargetPoint"]
    check(mapped == dict(row,m_cmdFlags=0x80108,m_vector=None,m_data=data),"Different initial order")
    return point


def project(source,gate,wells,intervals,parent_dir,controls,output):
    evidence = calibration(report_file(controls,CONTROL))
    legacy = receipt("command-descriptor-history-98858.json",DESCRIPTORS)["TEN"]
    check(legacy["state_1_prior_0x100"] == 1030 and legacy["state_1_prior_0x200100"] == 408
          and not legacy.get("wrong_state_from_physical_prior"),"State-one descriptor evidence")
    pinned(source,635140,SOURCE)
    geometry = verify_map(gate,wells)
    planes = terrain(gate),terrain(wells)
    old,raw,users,_,conflicts = windows(source,intervals)
    check(digest(raw) == SOURCE_GAME_SHA256,"Source member")
    with closing(MPQArchive(source)) as arc:
        tr = list(old.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
    states,primary = timeline(tr),recorded_histories(tr)
    p = target_protocol()
    parent = read_parent(parent_dir,BASE,INDEX,p)
    histories,frames = history(old,raw)
    selected,links,gaps,offsets = {},[],[],[]
    counts,actors = Counter(),Counter()
    for u,items in histories.items():
        choices = {i:tag for i,_,tag,_ in selected_orders(items)}
        for window,body,link in windows_for_user(items,parent):
            i,z,b,key,q,updates,missing = link
            tag = choices[i]
            if tag not in primary:
                continue
            name = actor(body,{(tag[0]<<18)|tag[1]},users[u],states,conflicts)
            check(primary[tag][:2] == (users[u],name.encode("ascii")),"Primary owner")
            actors[name] += 1
            order = body[0][1]
            shape = "P" if "TargetPoint" in order["m_data"] else "U"
            label = shape+("_interrupted" if z is None else "_closed")
            counts[label] += 1
            counts["existing_points"] += len(updates)-len(missing)
            counts["next_order" if window[-1][1]["_eventid"] == 27 else "next_activation"] += 1
            counts["state_one_pairs"] += sum(r.get("m_state") == 1 for _,r in window)
            points = [source_point(order,parent[i])]+[r["m_target"] for _,r in body[1:] if r["_eventid"] == 104]
            verify_points(points,planes,gaps,offsets)
            for n,r in window:
                prev,frame = frames[n]
                check(encode_physical(old,r,prev) == frame,"Source frame")
            for n,r in body[1:]:
                if n in parent:
                    continue
                check(n not in selected,"Overlapping intervals")
                selected[n] = dict(r,m_sequence=key)
            links.append(link)
    check(len(links) == 29 and len(selected) == 111 and counts["existing_points"] == 33,"Coverage")
    rows = [selected[n] for n in sorted(selected)]
    index = [[n,selected[n]["_gameloop"],selected[n]["_eventid"]] for n in sorted(selected)]
    wire = encode_game_events(rows,p)
    native = delta_rows(rows,p)
    check(native_encode(native) == wire and [f.event for f in iter_game_events(wire)] == native
          and [strip(r) for r in p.decode_replay_game_events(wire)] == rows,"Target wire")
    ledger,anchors = [json.dumps(a,separators=(",",":")).encode() for a in (index,sorted(links))]
    result = dict(source=SOURCE,baseline=len(parent),geometry=geometry,calibration=evidence,
                  windows=counts,actors=actors,updates=sum(r["_eventid"] == 104 for r in rows),
                  closes=sum(r["_eventid"] == 103 for r in rows),rows=len(rows),
                  minimum_xy_squared=min(gaps),aim_minus_ground=[min(offsets),max(offsets)],
                  wire_bytes=len(wire),wire_sha256=digest(wire),ledger_bytes=len(ledger),ledger_sha256=digest(ledger),
                  anchors_sha256=digest(anchors),sync_added=0,playback_verified=False)
    output.mkdir()
    (output/"game-inputs.private.bin").write_bytes(wire)
    (output/"ordinals.private.json").write_bytes(ledger)
    (output/"issue-anchors.private.json").write_bytes(anchors)
    (output/"receipt.json").write_bytes((json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","gate","wells","intervals","parent_dir","controls","output"):
        cli.add_argument(name,type=Path)
    print(project(**vars(cli.parse_args()))["wire_sha256"])
